import glob
import os
import re
import shutil
import subprocess

import rendercv_fonts
import typst
import yaml

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO_ROOT, "_data")
OUTPUT_DIR = "rendercv_output"
FINAL_PDF = os.path.join(REPO_ROOT, "assets/files/Goncalo_Sousa_CV.pdf")
# The site's own Inter, as static TTFs (SIL OFL 1.1, see scripts/fonts/OFL.txt):
# Typst can't read the site's variable woff2.
FONTS_DIR = os.path.join(REPO_ROOT, "scripts/fonts")

# RenderCV/Typst's Font Awesome set has no Credly brand icon (unlike the
# site's own Credly SVG). Tried "hexagon-check" (closest shape to Credly's
# hexagonal badges) and "certificate" (read as a medal/rosette, not a
# credential) — both in this package's map file but only "certificate"
# actually rendered; several other candidates (badge, badge-check, diploma,
# seal) rendered as broken/wrong glyphs too. Rather than settle for the best
# available Font Awesome icon, swap in the site's real Credly SVG after
# render — `rendercv` has no config option for a custom connection image, so
# this patches the generated Typst source directly before the final compile.
CREDLY_PLACEHOLDER_ICON = "id-badge"

def load(name):
    with open(f"{DATA_DIR}/{name}.yml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def sanitize(text):
    # RenderCV's markdown->Typst pass misreads a mid-sentence " - " as a new
    # bullet start (splitting the highlight in two); an en dash is unambiguous.
    return re.sub(r"(?<=\S) - (?=\S)", " – ", text)


def extract_devicon_titles(description):
    # Markdown images and the AWS <img> tags, in the order they are written.
    titles = [a or b for a, b in re.findall(r"!\[devicon\]\([^)]*'([^']*)'\)|title='([^']*)'", description)]
    seen = []
    for t in titles:
        if t not in seen:
            seen.append(t)
    return seen


experience_yml = load("Experience")
skills_yml = load("Skills")
certs_yml = load("Certificates")
edu_yml = load("Education")
projects_yml = load("Projects")
languages_yml = load("Languages")
intro_yml = load("Introduction")

# Dates are passed through as written in _data, so the PDF matches the site.
experience = []
for item in experience_yml["contents"]:
    company = f"[{item['title']}]({item['url']})" if item.get("url") else item["title"]
    experience.append({
        "company": company,
        "position": item["role"],
        "date": item["date"],
        "summary": item.get("context"),
        "highlights": [sanitize(d) for d in item["description"]],
    })

skills = []
for item in skills_yml["contents"]:
    tools = extract_devicon_titles(item["description"])
    skills.append({"label": item["title"], "details": ", ".join(tools)})

certifications = []
for item in certs_yml["contents"]:
    certifications.append({
        "name": item["title"],
        "date": item["date"],
        "summary": item.get("description"),
    })

education = []
for item in edu_yml["contents"]:
    institution = f"[{item['title']}]({item['url']})" if item.get("url") else item["title"]
    education.append({
        "institution": institution,
        "area": item.get("role", ""),
        "date": item["date"],
        "summary": item.get("description"),
    })

projects = []
# The section is hidden (commented out in _data) until there is something to show.
for item in projects_yml.get("contents") or []:
    projects.append({
        "name": item["title"],
        "highlights": list(item["description"]),
    })

languages = []
for item in languages_yml["contents"]:
    languages.append({"label": item["title"], "details": item["description"]})

intro_text = intro_yml["contents"][0]["description"].strip()

cv = {
    "cv": {
        "name": "Gonçalo Sousa",
        "headline": "DevOps Engineer",
        "location": "Seixal, Portugal",
        "photo": os.path.join(REPO_ROOT, "assets/img/profile.jpg"),
        # Network names instead of the same "gsousa7" four times.
        "custom_connections": [
            {"fontawesome_icon": "linkedin", "placeholder": "LinkedIn", "url": "https://www.linkedin.com/in/gsousa7"},
            {"fontawesome_icon": "github", "placeholder": "GitHub", "url": "https://github.com/gsousa7"},
            {"fontawesome_icon": "gitlab", "placeholder": "GitLab", "url": "https://gitlab.com/gsousa7"},
            # Icon here is a placeholder, swapped for the real Credly SVG
            # by patch_credly_icon() after rendercv's own render step.
            {"fontawesome_icon": CREDLY_PLACEHOLDER_ICON, "placeholder": "Credly", "url": "https://www.credly.com/users/gsousa7"},
        ],
        "sections": {
            "Introduction": [intro_text],
            "Skills": skills,
            "Experience": experience,
            "Certifications": certifications,
            "Education": education,
            **({"Projects": projects} if projects else {}),
            "Languages": languages,
        },
    },
    "design": {
        "theme": "classic",
        "page": {
            "size": "a4",
            "top_margin": "1.2cm",
            "bottom_margin": "1.3cm",
            "left_margin": "1.5cm",
            "right_margin": "1.5cm",
            # "Last updated in ..." note at the top of page 1 — noise on a
            # CV meant to be printed/downloaded, not tracked over time.
            "show_top_note": False,
        },
        "links": {
            # Small external-link glyph after every hyperlink — including
            # the company/institution links markdown_to_typst renders from
            # the [text](url) syntax embedded in company/institution above,
            # matching the site's own .external-link-icon next to company
            # names — so a reader can tell at a glance which text is a link.
            "show_external_link_icon": True,
        },
        "colors": {
            # Same as the site: dark text for the name, green for the job
            # title, section titles and links.
            "name": "rgb(32, 36, 36)",
            "headline": "rgb(61, 114, 93)",
            "connections": "rgb(32, 36, 36)",
            "section_titles": "rgb(61, 114, 93)",
            "links": "rgb(61, 114, 93)",
        },
        "typography": {
            # Left-aligned: justified text makes Typst split words at line ends.
            "alignment": "left",
            "line_spacing": "0.7em",
            "font_family": {
                "body": "Inter",
                "name": "Inter",
                "headline": "Inter",
                "connections": "Inter",
                "section_titles": "Inter",
            },
            "font_size": {
                "body": "10pt",
                "name": "21pt",
                "headline": "12pt",
                "connections": "9pt",
            },
            "bold": {
                "headline": True,
            },
        },
        "header": {
            "photo_width": "2.7cm",
            "space_below_name": "0.45cm",
            "space_below_headline": "0.5cm",
            "space_below_connections": "0.4cm",
        },
        "sections": {
            # The date range is enough; a duration would need a second line.
            "show_time_spans_in": [],
            "space_between_regular_entries": "1.2em",
            "space_between_text_based_entries": "0.5em",
        },
        "section_titles": {
            "space_above": "0.6cm",
            "space_below": "0.28cm",
        },
        # Sizes above and here are tuned to fill exactly two A4 pages: check the
        # page count after adding text (e.g. when Projects comes back).
        "entries": {
            "date_and_location_width": "4.1cm",
            # False lets bullets use the full page width below the header.
            "short_second_row": False,
            # A long job may continue on the next page instead of leaving a gap.
            "allow_page_break": True,
            "summary": {"space_above": "0.08cm"},
            "highlights": {"space_above": "0.08cm", "space_between_items": "0.12cm"},
        },
        "templates": {
            "education_entry": {
                # Default degree_column ("**DEGREE**") still reserves its
                # 1cm width even when no `degree` field is set, pushing
                # every education entry's text over unnecessarily.
                "degree_column": None,
            },
        },
    },
    "locale": {"language": "english"},
    "settings": {
        "current_date": "today",
        "render_command": {"output_folder": "rendercv_output"},
    },
}

def patch_credly_icon(typ_path):
    credly_svg = os.path.join(os.path.dirname(typ_path), "credly.svg")
    shutil.copy(os.path.join(REPO_ROOT, "assets/img/credly.svg"), credly_svg)

    old = f'#connection-with-icon("{CREDLY_PLACEHOLDER_ICON}")[Credly]'
    new = '#box[#image("credly.svg", height: 0.9em)] #h(0.05cm) #box[Credly]'
    text = open(typ_path, encoding="utf-8").read()
    if old not in text:
        raise RuntimeError(
            "Credly connection pattern not found in generated Typst — "
            "rendercv's connection template may have changed."
        )
    open(typ_path, "w", encoding="utf-8").write(text.replace(old, new))


yaml_path = "Goncalo_Sousa_CV.yaml"
with open(yaml_path, "w", encoding="utf-8") as f:
    yaml.dump(cv, f, sort_keys=False, allow_unicode=True, width=1000)
print(f"wrote {yaml_path}")

subprocess.run(["rendercv", "render", yaml_path], check=True)

typ_files = glob.glob(os.path.join(OUTPUT_DIR, "*.typ"))
if len(typ_files) != 1:
    raise RuntimeError(f"expected exactly one .typ file in {OUTPUT_DIR}, found {typ_files}")
typ_path = typ_files[0]

patch_credly_icon(typ_path)
print(f"patched Credly icon in {typ_path}")

# Plain typst.compile() doesn't know about rendercv's bundled fonts (Source
# Sans 3, Font Awesome, etc.) and silently falls back to whatever Typst
# finds on the system instead — wrong body font and misshapen icons, with
# no error raised. rendercv's own `render` command sets these explicitly
# (rendercv/renderer/pdf_png.py:get_typst_compiler); replicated here since
# recompiling after the Credly patch bypasses that step.
compiler = typst.Compiler(root=OUTPUT_DIR, font_paths=[*rendercv_fonts.paths_to_font_folders, FONTS_DIR])
# assets/files/ holds nothing else git-tracked (the PDF itself is
# gitignored — see .gitignore), so git never creates the directory on a
# fresh checkout; a clean CI clone would otherwise fail here with
# "No such file or directory".
os.makedirs(os.path.dirname(FINAL_PDF), exist_ok=True)
compiler.compile(input=typ_path, output=FINAL_PDF)
print(f"wrote {FINAL_PDF}")
