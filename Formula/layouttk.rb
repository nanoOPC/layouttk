class Layouttk < Formula
  desc "GDSII and OASIS toolkit for offline layout processing"
  homepage "https://layouttk.readthedocs.io/"
  url "https://codeload.github.com/nanoOPC/layouttk/tar.gz/27f61241f1447b8095198131e7913b8210bf5bc9"
  version "0.5.1"
  sha256 "863c684577b18f4d52e03eda677ac8061b7c8428be4282c778bd73e8c5c2767e"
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
    assert_match "--summary", shell_output("#{bin}/layouttk inventory --help")
    assert_path_exists share/"layouttk/skills/layouttk/SKILL.md"
  end
end
