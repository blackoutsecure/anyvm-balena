#!/usr/bin/env ruby
require "cgi"
require "fileutils"
require "json"
require "optparse"
require "yaml"
require_relative "marketplace-manifests"

root = File.expand_path("..", __dir__)
canonical = "https://github.com/blackoutsecure/anyvm-balena"
options = { kind: "app", arch: "arm64", ref: "main" }
parser = OptionParser.new do |args|
  args.banner = "Usage: ruby scripts/package-marketplace.rb --repository URL --output .work/PATH [options]"
  args.on("--kind NAME", %w[app block]) { |value| options[:kind] = value }
  args.on("--arch NAME", %w[amd64 arm64], "Default: arm64") { |value| options[:arch] = value }
  args.on("--repository URL") { |value| options[:repository] = value }
  args.on("--ref REF") { |value| options[:ref] = value }
  args.on("--output PATH") { |value| options[:output] = value }
end

begin
  parser.parse!
  raise ArgumentError, parser.banner unless ARGV.empty? && options[:repository] && options[:output]
  repository = options[:repository].delete_suffix("/")
  match = /\Ahttps:\/\/github\.com\/([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+)\z/.match(repository)
  raise ArgumentError, "repository must be a canonical HTTPS GitHub owner/repo URL" unless match
  if match.captures.any? { |part| %w[. ..].include?(part) || part.end_with?(".git") }
    raise ArgumentError, "repository must name an owner and repository without .git suffix"
  end
  raise ArgumentError, "ref must be a branch, tag or commit without slashes" unless /\A[A-Za-z0-9][A-Za-z0-9_.-]*\z/.match?(options[:ref])
  output = File.expand_path(options[:output])
  unless output.start_with?(File.join(root, ".work") + File::SEPARATOR)
    raise ArgumentError, "output must be a new directory inside this worktree's .work/"
  end
  ancestor = root
  output.delete_prefix(root + File::SEPARATOR).split(File::SEPARATOR).each do |part|
    ancestor = File.join(ancestor, part)
    raise ArgumentError, "output path must not traverse symlinks" if File.symlink?(ancestor)
  end
  raise ArgumentError, "output exists; no files were overwritten" if File.exist?(output) || File.symlink?(output)

  MarketplaceManifests.sync(root, check: true)
  manifest = YAML.safe_load(File.read(File.join(root, "balena-#{options[:kind]}.yml")))
  arch = options[:arch] == "arm64" ? "aarch64" : "amd64"
  manifest["name"] += arch == "aarch64" ? " (ARM64)" : " (x64)"
  devices = JSON.parse(File.read(File.join(root, "tests/balena-device-types.json")))
  manifest.fetch("data")["defaultDeviceType"] = "generic-#{arch}"
  manifest.fetch("data")["supportedDeviceTypes"] = devices.fetch(arch)
  logo = if repository.downcase == canonical
           manifest.fetch("assets").fetch("logo")
         else
           { "type" => "blob.asset",
             "data" => { "url" => "https://raw.githubusercontent.com/#{match[1]}/#{match[2]}/#{options[:ref]}/logo.png" } }
         end
  manifest["assets"] = {
    "repository" => { "type" => "blob.asset", "data" => { "url" => repository } },
    "logo" => logo,
  }

  FileUtils.mkdir_p(output)
  %w[LICENSE .dockerignore logo.png Dockerfile.anyvm.template
     container/install-anyvm-packages.sh container/anyvm.py
     container/anyvm_catalog.py container/anyvm_images.py
     scripts/qmp-command.py scripts/anyvm-health.py scripts/anyvm-profile.py
     scripts/lib/balena.py].each do |relative|
    destination = File.join(output, relative)
    FileUtils.mkdir_p(File.dirname(destination))
    FileUtils.cp(File.join(root, relative), destination)
  end
  compose = YAML.safe_load(File.read(File.join(root, "docker-compose.yml")))
  service = compose.fetch("services").fetch("anyvm")
  service.fetch("build")["context"] = "."
  service.fetch("labels")["io.balena.features.requires.arch.sw"] = arch
  service.fetch("environment")["ANYVM_GUEST_ARCH"] = arch
  File.write(File.join(output, "docker-compose.yml"), YAML.dump(compose))
  File.write(File.join(output, "balena.yml"), YAML.dump(manifest))
  instructions = if options[:kind] == "app"
                   device_type = CGI.escape(manifest.fetch("data").fetch("defaultDeviceType"))
                   "[![Deploy with balena](https://www.balena.io/deploy.svg)](https://dashboard.balena-cloud.com/deploy?repoUrl=#{CGI.escape(repository)}&defaultDeviceType=#{device_type})"
                 else
                   "Add this Block to your balena App and supply the Compose settings below."
                 end
  File.write(File.join(output, "README.md"), <<~README)
    # #{manifest.fetch("name")}

    #{manifest.fetch("description")}

    #{instructions}

    Source and documentation: #{canonical}

    ## Quick start

    Set these `anyvm` service variables in balenaCloud:

    ```env
    ANYVM_OS=debian
    ANYVM_ENABLE_EXPERIMENTAL=1
    ```

    The adapter downloads and verifies a ready-to-boot image from AnyVM's pinned
    builder for #{options[:arch]}. No image preparation or URL is needed.
    Stock health checks QEMU, not applications inside the guest.
    Use a fresh volume when selecting a different OS.

    ### Custom images (optional)

    Bring a reviewed, installed standalone #{options[:arch]} qcow2, not an ISO,
    compressed archive or board-specific disk. The guest must already provide
    networking, [HTTP readiness and ACPI shutdown](#{canonical}#guest-readiness-and-shutdown).
    No guest is bundled or automatically installed.

    With Python 3 and `qemu-img` on your workstation:

    ```sh
    python3 scripts/anyvm-profile.py /path/to/guest.qcow2 \\
      --url https://images.example.org/guest.qcow2 \\
      --os debian --release 13 --arch #{options[:arch]} \\
      --set ANYVM_MEMORY_MB=768 --set ANYVM_CPUS=1 > .env.anyvm
    ```

    Replace the example path/URL and select the profile matching your image.
    The helper validates the local qcow2 and calculates its size and SHA-512.
    It does not upload, install or verify the provenance of the image.
    Add the printed values as service variables for `anyvm` in balenaCloud;
    set `ANYVM_ENABLE_EXPERIMENTAL=1` last. The file is not auto-imported.
    Use a matching Linux/KVM host with usable `/dev/kvm` and sufficient resources.

    A Block consumer must supply the service's `/data` volume, tmpfs mounts,
    device mapping, resource limits and stop grace from the exported Compose
    file; the image alone does not provide those settings.

    ## Configure and operate

    - `--list --json` lists the shared catalog; it is not a boot certification.
    - `--variables --json` lists accepted variables. Add optional settings with
      repeated `--set ANYVM_NAME=VALUE`; unsupported/duplicate settings fail.
    - Persistent guest state is the default. `--state-mode temporary` creates a
      fresh overlay and firmware on the supplied 256 MiB tmpfs each start.
    - CPU/RAM variables do not raise Compose resource caps. Set application port
      forwards explicitly; container loopback is the default, not LAN exposure.
    - Stop before backing up the whole volume. A new OS/image/profile needs a
      separate volume; release rollback does not undo guest writes.

    ## Credits and license

    A community extension of [AnyVM](https://anyvm.org/) for balena, by
    Blackout Secure. Not affiliated with or supported by AnyVM or balena.
    Adapter code is MIT licensed (see `LICENSE`). AnyVM, QEMU and guest images
    keep their own licenses.
  README
  puts "Prepared #{options[:kind]} source in #{output}; nothing was uploaded or published."
rescue ArgumentError, OptionParser::ParseError, Psych::Exception, SystemCallError => error
  warn "ERROR: #{error.message}"
  exit 1
end
