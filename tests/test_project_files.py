import io
import unittest
import zipfile

import project_files


class ProjectFileValidationTests(unittest.TestCase):
    def test_text_file_is_validated_and_mime_is_server_selected(self):
        metadata, content = project_files.validate_upload(
            "requirements.txt", b"Create a website.\n", "application/x-executable"
        )
        self.assertEqual(metadata["content_type"], "text/plain")
        self.assertEqual(metadata["scan_status"], "quarantined")
        self.assertFalse(metadata["ai_access"])
        self.assertEqual(content, b"Create a website.\n")

    def test_rejects_unsupported_or_mismatched_files(self):
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload("payload.exe", b"MZ" + b"0" * 20)
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload("picture.png", b"not a png")
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload("data.json", b"{bad json}")

    def test_filename_is_reduced_to_safe_basename(self):
        metadata, _ = project_files.validate_upload("../../my drawing.obj", b"# model\nv 0 0 0\n")
        self.assertEqual(metadata["original_filename"], "my_drawing.obj")
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload(".secret", b"secret")

    def test_file_size_limit(self):
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload("large.txt", b"a" * (project_files.MAX_FILE_BYTES + 1))

    def test_validates_image_magic_bytes(self):
        metadata, _ = project_files.validate_upload("photo.png", b"\x89PNG\r\n\x1a\n" + b"test")
        self.assertEqual(metadata["content_type"], "image/png")

    def test_validates_step_and_dxf_headers(self):
        step = b"ISO-10303-21;\nHEADER;\nENDSEC;\n"
        dxf = b"0\nSECTION\n2\nHEADER\n0\nENDSEC\n"
        self.assertEqual(project_files.validate_upload("part.step", step)[0]["extension"], ".step")
        self.assertEqual(project_files.validate_upload("drawing.dxf", dxf)[0]["extension"], ".dxf")
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload("part.step", b"not a step file")

    def test_validates_openxml_package_and_rejects_traversal(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("[Content_Types].xml", "<Types/>")
            archive.writestr("word/", "")
            archive.writestr("word/document.xml", "<document/>")
        metadata, _ = project_files.validate_upload("brief.docx", buffer.getvalue())
        self.assertEqual(metadata["extension"], ".docx")

        bad = io.BytesIO()
        with zipfile.ZipFile(bad, "w") as archive:
            archive.writestr("../word/document.xml", "<document/>")
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload("bad.docx", bad.getvalue())

    def test_validates_mobile_images_and_audio_video_references(self):
        heic = b"\x00\x00\x00\x18ftypheic"
        mp4 = b"\x00\x00\x00\x18ftypisom"
        mov = b"\x00\x00\x00\x18ftypqt  "
        webm = b"\x1a\x45\xdf\xa3" + b"webm"
        mp3 = b"ID3" + b"\x04\x00\x00" + b"\x00" * 8
        wav = b"RIFF" + b"\x00\x00\x00\x10" + b"WAVE"
        self.assertEqual(project_files.validate_upload("phone.heic", heic)[0]["content_type"], "image/heic")
        self.assertEqual(project_files.validate_upload("clip.mp4", mp4)[0]["content_type"], "video/mp4")
        self.assertEqual(project_files.validate_upload("clip.mov", mov)[0]["content_type"], "video/quicktime")
        self.assertEqual(project_files.validate_upload("clip.webm", webm)[0]["content_type"], "video/webm")
        self.assertEqual(project_files.validate_upload("voice.mp3", mp3)[0]["content_type"], "audio/mpeg")
        self.assertEqual(project_files.validate_upload("voice.wav", wav)[0]["content_type"], "audio/wav")
        with self.assertRaises(project_files.ProjectFileError):
            project_files.validate_upload("clip.mp4", b"not an mp4")

    def test_parse_single_multipart_file(self):
        boundary = "greenco-test-boundary"
        body = (
            "--" + boundary + "\r\n"
            'Content-Disposition: form-data; name="file"; filename="brief.txt"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "Project brief\r\n"
            "--" + boundary + "--\r\n"
        ).encode()
        filename, content, content_type = project_files.parse_multipart_file(
            "multipart/form-data; boundary=" + boundary, body
        )
        self.assertEqual(filename, "brief.txt")
        self.assertEqual(content, b"Project brief")
        self.assertEqual(content_type, "text/plain")

    def test_rejects_extra_multipart_fields(self):
        boundary = "greenco-test-boundary"
        body = (
            "--" + boundary + "\r\n"
            'Content-Disposition: form-data; name="member_id"\r\n\r\n'
            "attacker-controlled\r\n"
            "--" + boundary + "--\r\n"
        ).encode()
        with self.assertRaises(project_files.ProjectFileError):
            project_files.parse_multipart_file("multipart/form-data; boundary=" + boundary, body)


if __name__ == "__main__":
    unittest.main()
