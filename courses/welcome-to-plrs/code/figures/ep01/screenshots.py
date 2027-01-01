"""Screenshots of OzAtlas for the boards of episode 1. Source: OzAtlas, own website, 2027-01-02 (files supplied by Phil).

site_research, site_tools and site_courses are copied unchanged. In site_news_list every headline is made unreadable:
each line is averaged into wide blocks (this cannot be undone) and then smoothed. The date and the numbers stay."""
import shutil
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[4]
RUN = 'E-20270102-001120'
SOURCE = ROOT / '00_Requirements' / RUN / 'references'
TARGET = ROOT / '05_Images' / RUN / 'assets' / 'ep01'
TARGET.mkdir(parents=True, exist_ok=True)

for name in ('site_research.png', 'site_tools.png', 'site_courses.png'):
    shutil.copyfile(SOURCE / name, TARGET / name)
    print(name, Image.open(TARGET / name).size)

news = Image.open(SOURCE / 'site_news_list.png').convert('RGB')
print('site_news_list.png', news.size)


BACK = news.getpixel((880, 20))


def hide(box, lines, block, smooth=5):
    """Clear the box; each line of text becomes one row of wide blocks that keep only the average brightness."""
    x0, y0, x1, y1 = box
    clean = Image.new('RGB', (x1 - x0, y1 - y0), BACK)
    for a, b in lines:
        part = news.crop((x0, a, x1, b))
        row = part.resize((part.width // block, 1), Image.BOX).resize(part.size, Image.BICUBIC)
        clean.paste(row.point(lambda v: min(int(v * 1.15), 255)), (0, a - y0))
    news.paste(clean.filter(ImageFilter.GaussianBlur(smooth)), box)


hide((20, 62, 866, 190), [(80, 112), (136, 168)], 56)      # the big headline under the date
for n in range(10):                                        # rows are 57.6 pixels high
    y = 197.5 + n * 57.6
    hide((58, round(y + 5), 866, round(y + 53)), [(round(y + 20), round(y + 40))], 40)
news.save(TARGET / 'site_news_list_hidden.png')
