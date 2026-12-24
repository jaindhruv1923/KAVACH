import os
import sys
import unittest
from unittest.mock import patch, mock_open

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
SCRIPT_PATH = os.path.join(
    REPO_ROOT, "PRJ-IV &AgenticAi Final Work", "kavach_platform", "scripts"
)

if SCRIPT_PATH not in sys.path:
    sys.path.insert(0, SCRIPT_PATH)

import fix_academic_chips_sizing as script_mod


class TestFixAcademicChipsSizing(unittest.TestCase):
    def test_update_academic_js_standard(self):
        js_input = (
            '"dp": {\n'
            'stripHtml += `<button type="button" class="academic-pillar-chip ${isActive ? \'active\' : \'\'}" '
            'onclick="window.selectAcademicPillar(\'${key}\')"><span class="pillar-num-badge">${p.num}</span>'
            '<span>${p.name}</span></button>`;'
        )

        m = mock_open(read_data=js_input)
        with patch("builtins.open", m):
            script_mod.update_academic_js()

        handle = m()
        written_content = "".join(call.args[0] for call in handle.write.call_args_list)
        self.assertIn('shortName: "Differential Privacy"', written_content)
        self.assertIn("pillar-chip-name", written_content)

    def test_update_academic_js_fallback(self):
        js_input = 'const html = "<span>${p.name}</span>";'

        m = mock_open(read_data=js_input)
        with patch("builtins.open", m):
            script_mod.update_academic_js()

        handle = m()
        written_content = "".join(call.args[0] for call in handle.write.call_args_list)
        self.assertIn('<span class="pillar-chip-name">${p.shortName || p.name}</span>', written_content)

    def test_update_index_html_standard(self):
        html_input = (
            '<div id="academic-pillars-strip" class="academic-pillars-strip" '
            'style="display:flex;gap:8px;overflow-x:auto;padding:12px 4px 14px;margin-bottom:14px;-webkit-overflow-scrolling:touch;"></div>\n'
            '<link rel="stylesheet" href="style.css?v=1.0.0">\n'
            '<script src="academic_weapon.js?v=1.0.0"></script>\n'
            '<script src="app.js?v=1.0.0"></script>'
        )

        m = mock_open(read_data=html_input)
        with patch("builtins.open", m):
            script_mod.update_index_html()

        handle = m()
        written_content = "".join(call.args[0] for call in handle.write.call_args_list)
        self.assertIn('<div id="academic-pillars-strip" class="academic-pillars-strip"></div>', written_content)
        self.assertIn("style.css?v=4.3.0", written_content)
        self.assertIn("academic_weapon.js?v=4.3.0", written_content)
        self.assertIn("app.js?v=4.3.0", written_content)

    def test_update_index_html_fallback(self):
        html_input = (
            '<div id="academic-pillars-strip" class="academic-pillars-strip" style="color:red;"></div>\n'
            'style.css?v=2.1.0'
        )

        m = mock_open(read_data=html_input)
        with patch("builtins.open", m):
            script_mod.update_index_html()

        handle = m()
        written_content = "".join(call.args[0] for call in handle.write.call_args_list)
        self.assertIn('<div id="academic-pillars-strip" class="academic-pillars-strip"></div>', written_content)
        self.assertIn("style.css?v=4.3.0", written_content)

    def test_update_style_css_standard(self):
        css_input = (
            ".academic-pillars-strip {\n  display: flex;\n}\n"
            ".academic-pillar-chip {\n  padding: 4px;\n}\n"
        )

        m = mock_open(read_data=css_input)
        with patch("builtins.open", m):
            script_mod.update_style_css()

        handle = m()
        written_content = "".join(call.args[0] for call in handle.write.call_args_list)
        self.assertIn("grid-template-columns: repeat(5, 1fr) !important;", written_content)
        self.assertIn("height: 38px !important;", written_content)
        self.assertIn(".pillar-chip-name {", written_content)

    def test_update_style_css_existing_name(self):
        css_input = (
            ".academic-pillars-strip {\n  display: flex;\n}\n"
            ".academic-pillar-chip {\n  padding: 4px;\n}\n"
            ".pillar-chip-name {\n  text-align: left;\n}\n"
        )

        m = mock_open(read_data=css_input)
        with patch("builtins.open", m):
            script_mod.update_style_css()

        handle = m()
        written_content = "".join(call.args[0] for call in handle.write.call_args_list)
        self.assertEqual(written_content.count(".pillar-chip-name {"), 1)


if __name__ == "__main__":
    unittest.main()
