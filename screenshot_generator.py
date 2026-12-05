"""Frame extraction/contact-sheet helper for authorized media sources.
The caller must pass a short-lived media URL returned by an approved Tango API.
Never pass browser cookies, private endpoints, or credentials in URL arguments.
"""
from pathlib import Path
import subprocess, tempfile
from PIL import Image, ImageOps, ImageDraw
import imageio_ffmpeg

def capture_contact_sheet(authorized_media_url: str, output_path: str,
                          frame_count: int = 9, interval_seconds: int = 10,
                          columns: int = 3, cell_width: int = 480):
    if not authorized_media_url.startswith("https://"):
        raise ValueError("Only an HTTPS media URL from the authorized provider adapter is accepted")
    if not 2 <= frame_count <= 24: raise ValueError("frame_count must be between 2 and 24")
    if not 1 <= interval_seconds <= 300: raise ValueError("interval_seconds must be between 1 and 300")
    if not 1 <= columns <= 6: raise ValueError("columns must be between 1 and 6")
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as td:
        pattern=str(Path(td)/"frame_%03d.jpg")
        vf=f"fps=1/{interval_seconds},scale={cell_width}:-2"
        cmd=[ffmpeg,"-hide_banner","-loglevel","error","-rw_timeout","15000000",
             "-i",authorized_media_url,"-vf",vf,"-frames:v",str(frame_count),"-q:v","3",pattern]
        # A live input is sampled for at most frame_count * interval + grace seconds.
        try:
            subprocess.run(cmd,check=True,timeout=frame_count*interval_seconds+45,
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        except subprocess.TimeoutExpired as e:
            raise RuntimeError("Frame sampling timed out; try a shorter interval or verify the provider media URL") from e
        frames=sorted(Path(td).glob("frame_*.jpg"))
        if len(frames)<2: raise RuntimeError("The authorized media source did not provide enough frames")
        thumbs=[]
        for i,fp in enumerate(frames):
            im=Image.open(fp).convert("RGB")
            im.thumbnail((cell_width, 800))
            canvas=Image.new("RGB",(cell_width,im.height+30),"white")
            canvas.paste(im,((cell_width-im.width)//2,0))
            ImageDraw.Draw(canvas).text((8,im.height+7),f"Frame {i+1}",fill="black")
            thumbs.append(canvas)
        rows=(len(thumbs)+columns-1)//columns
        cell_h=max(x.height for x in thumbs)
        sheet=Image.new("RGB",(columns*cell_width,rows*cell_h),(245,245,245))
        for i,im in enumerate(thumbs): sheet.paste(im,((i%columns)*cell_width,(i//columns)*cell_h))
        out=Path(output_path); out.parent.mkdir(parents=True,exist_ok=True)
        sheet.save(out,format="JPEG",quality=88,optimize=True)
        return str(out)
