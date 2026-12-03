import hashlib, io, json, pathlib, tempfile, unittest, zipfile
from unittest.mock import patch
from tunnel_install import expected_hash, select_release, install

class TunnelInstallerTests(unittest.TestCase):
    def make_release(self):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,"w") as z:
            z.writestr("bundle/bin/tunnel-client.exe",b"verified-binary")
        blob=buffer.getvalue()
        name="tunnel-client-v0.0.1-windows-amd64.zip"
        checks=(hashlib.sha256(blob).hexdigest()+"  "+name+"\n").encode()
        release={"tag_name":"v0.0.1","assets":[
            {"name":name,"size":len(blob),"browser_download_url":"https://example.com/archive"},
            {"name":"SHA256SUMS.txt","size":len(checks),"browser_download_url":"https://example.com/sums"}]}
        return release,blob,checks

    def test_platform_selection(self):
        release,*_=self.make_release()
        asset,_=select_release(release,"windows","AMD64")
        self.assertEqual(asset["name"],"tunnel-client-v0.0.1-windows-amd64.zip")
        with self.assertRaises(RuntimeError):
            select_release(release,"darwin","arm64")

    def test_supported_architectures_and_missing_assets(self):
        release,_,_=self.make_release()
        for system, machine, arch in (("Windows","AMD64","amd64"),("Windows","ARM64","arm64"),("Linux","x86_64","amd64"),("Linux","aarch64","arm64")):
            with self.subTest(system=system,machine=machine):
                name=f"tunnel-client-v0.0.1-{system.lower()}-{arch}.zip"
                candidate={**release,"assets":[{**release["assets"][0],"name":name},release["assets"][1]]}
                asset,checksum=select_release(candidate,system,machine)
                self.assertEqual(asset["name"],name)
                self.assertEqual(checksum["name"],"SHA256SUMS.txt")
                with self.assertRaises(RuntimeError):
                    select_release({**candidate,"assets":[asset]},system,machine)
        with self.assertRaises(RuntimeError):
            select_release(release,"windows","arm64")

    def test_expected_checksum(self):
        release,blob,checks=self.make_release()
        self.assertEqual(expected_hash(checks.decode(),release["assets"][0]["name"]),
                         hashlib.sha256(blob).hexdigest())
        with self.assertRaises(ValueError):
            expected_hash(checks.decode(),"missing.zip")

    def test_valid_archive_installs(self):
        release,blob,checks=self.make_release()
        def fetcher(url):
            return blob if url.endswith("archive") else checks
        with tempfile.TemporaryDirectory() as folder,patch("tunnel_install.platform.system",return_value="Windows"),patch("tunnel_install.platform.machine",return_value="AMD64"):
            details=install(release,fetcher=fetcher,destination=folder)
            self.assertEqual(pathlib.Path(details["binary"]).read_bytes(),b"verified-binary")

    def test_tampered_archive_rejected(self):
        release,blob,checks=self.make_release()
        with tempfile.TemporaryDirectory() as folder,patch("tunnel_install.platform.system",return_value="Windows"),patch("tunnel_install.platform.machine",return_value="AMD64"):
            with self.assertRaises(ValueError):
                install(release,fetcher=lambda url: blob+b"tampered" if url.endswith("archive") else checks,
                        destination=folder)
            self.assertFalse((pathlib.Path(folder)/"tunnel-client.exe").exists())

if __name__=="__main__":
    unittest.main(verbosity=2)
