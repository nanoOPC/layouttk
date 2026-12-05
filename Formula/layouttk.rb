class Layouttk < Formula
  desc "GDSII and OASIS toolkit for offline layout processing"
  homepage "https://layouttk.readthedocs.io/"
  url "https://codeload.github.com/nanoOPC/layouttk/tar.gz/594b74b61dad714ebf06695cc5f8ec2e0c2989f4"
  version "0.5.0"
  sha256 "aac6a230f483315c13f94216a09aba1081b5e79b360ca3f5e0329dd9a6329b98"
  license "MIT"

  depends_on "rust" => :build

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :big_sur
  end

  on_linux do
    depends_on arch: :x86_64
  end

  def install
    system "cargo", "install", *std_cargo_args(path: ".")
    (share/"layouttk").install "docs"
    (share/"layouttk/skills").install ".agents/skills/layouttk"
    (share/"licenses/layouttk").install "LICENSE", "NOTICE", "THIRD-PARTY-LICENSES.txt", "licenses"
  end

  test do
    assert_equal "layouttk #{version}\n", shell_output("#{bin}/layouttk --version")
    assert_match "offset", shell_output("#{bin}/layouttk describe --json geometry offset")
    assert_match "Extract one layer", shell_output("#{bin}/layouttk guide --lang en")
    assert_match "JSONL", shell_output("#{bin}/layouttk batch --help")
    assert_path_exists share/"layouttk/skills/layouttk/SKILL.md"
  end
end
