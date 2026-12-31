"""Silent comparison panels shared by Manim and a standalone Pillow/FFmpeg render."""
from functools import lru_cache
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont
from flood import DEMO, parse, solve, region, lower_bound, strong_bound

BG, INK, MUTED, TEAL, PANEL = '#0b1424', '#f6f8ff', '#acbdd5', '#61ecd2', '#182841'
NAMES = ('Brute force', 'Backtracking', 'Depth pruning', 'Branch and bound')
TONES = ('#ffd565', '#95abff', '#67b5ff', TEAL)
GRID = parse(DEMO)
RUNS = [solve(GRID, key) for key in ('brute', 'bt', 'fast', 'bnb')]
assert all(r.path == 'RBRY' for r in RUNS)


@lru_cache(None)
def font(size, bold=True):
    for name in (('DejaVuSans-Bold.ttf', 'arialbd.ttf') if bold else ('DejaVuSans.ttf', 'arial.ttf')):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def panel(index, progress=1):
    image = Image.new('RGB', (960, 540), BG)
    draw = ImageDraw.Draw(image)
    def text(x,y,value,size,color=INK,bold=True):
        draw.text((x,y),str(value),font=font(size,bold),fill=color,anchor='lm')

    text(48,40,'23CSE211    /    TEAM 10      •      FLOOD',16,TEAL)
    text(842,40,f'0{index+1} / 04',16,MUTED)
    draw.line((48,72,912,72),fill='#344761',width=2)
    text(48,114,('How much work finds four moves?', 'Which nodes produce children?',
                 'What changes when DFS prunes?', 'Can three moves ever be enough?')[index],34)
    if index < 3:
        for i,run in enumerate(RUNS):
            y = 185 + i*63
            count = (run.nodes,run.expanded,run.cuts)[index]
            text(48,y,NAMES[i],20,TONES[i])
            draw.rounded_rectangle((306,y-12,825,y+12),radius=8,fill=PANEL)
            width = int(519*count/(46,32,8)[index]*progress)
            if width:
                draw.rounded_rectangle((306,y-12,306+width,y+12),radius=min(8,width//2),fill=TONES[i])
            text(853,y,round(count*progress),24)
    else:
        cells=region(GRID)[0]
        for i,row in enumerate(GRID):
            for j,c in enumerate(row):
                x,y=50+61*j,158+61*i
                draw.rounded_rectangle((x,y,x+54,y+54),8,fill={'B':'#67b5ff','R':'#ff7879','Y':'#ffd565'}[c],
                                       outline=INK if (i,j) in cells else BG,width=3)
                text(x+19,y+27,c,22,BG)
        for i,(label,value) in enumerate([
                ('Outside colours',lower_bound(GRID,cells)),
                ('Distance bound',strong_bound(GRID,cells)),
                ('Move limit',3)]):
            text(355,196+75*i,label,23,MUTED)
            text(789,196+75*i,value,31,TEAL if i==1 else INK)
    draw.line((48,426,912,426),fill='#344761',width=2)
    text(48,461,('Generated nodes include the start, goals and cut nodes.',
                 'Expansions count only nodes that generate children.',
                 'Eight unfinished paths have already used the best length.',
                 'At least four moves are needed. The cap is three.')[index],21,TEAL)
    text(48,499,('FIFO tries non-growing moves, but stops at its first shortest solution.',
                 'The heap expands five nodes. Plain DFS expands thirty-two.',
                 'Stopping there saves nine generated nodes on this board.',
                 'The distance test rules out the whole tree at the root.')[index],19,INK,False)
    return image


def render():
    output=Path(__file__).with_name('Comparison.mp4')
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24',
             '-video_size','960x540','-framerate','12','-i','-','-an',
             '-c:v','libx264','-pix_fmt','yuv420p','-crf','23','-movflags','+faststart',str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for index in range(4):
            if index < 3:
                for frame in range(1,10):
                    encoder.stdin.write(panel(index, 1-(1-frame/10)**3).tobytes())
            hold=panel(index).tobytes()
            for _ in range(51 if index<3 else 60):
                encoder.stdin.write(hold)
    if encoder.returncode:
        raise SystemExit('FFmpeg could not render the comparison.')


if __name__=='__main__':
    render()
