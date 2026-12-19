import io

from PIL import Image, ImageDraw

from episode import Episode


def save_gif(ep: Episode, path: str = "episode.gif") -> None:
    """One GIF frame per stored camera frame, captioned with the time, the VLA's instruction and Jev's last answer."""
    frames, instruction, p = [], "", None
    for row in ep.log:
        if row["instruction"] != instruction:
            instruction, p = row["instruction"], None  # a new skill started
        if row["event"] and row["event"]["type"] == "check":
            p = row["event"]["p_success"]
        if row["frame"]:
            img = Image.open(io.BytesIO(row["frame"])).convert("RGB")
            caption = f"t={row['t']:.1f}s   VLA: {instruction or 'idle'}" + (f"   Jev: {p:.2f}" if p is not None else "")
            ImageDraw.Draw(img).text((8, 300), caption, fill="black")
            frames.append(img)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=500, loop=0)  # frames are 0.5 s apart
    print(f"replay saved to {path}")
