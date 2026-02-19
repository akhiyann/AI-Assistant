import re
import os

input_md = "help_doc.md"
output_md = "help_doc_updated.md"
images_dir = "images"

image_files = os.listdir(images_dir)
image_map = {}
for f in image_files:
    name, ext = os.path.splitext(f)
    image_map[name] = f

pattern = re.compile(r"!\[\]\[(image\d+)\]")

def replacer(match):
    image_name = match.group(1)
    if image_name in image_map:
        return f"![{image_name}]({images_dir}/{image_map[image_name]})"
    return match.group(0)

with open(input_md, "r", encoding="utf-8") as f:
    content = f.read()

fixed_md = pattern.sub(replacer, content)

with open(output_md, "w", encoding="utf-8") as f:
    f.write(fixed_md)

print("✅ Markdown processed. Placeholders replaced with actual image paths!")
