"""Render an authorized local VOD segment. Requires ffmpeg with libass."""
import argparse, pathlib, re, subprocess, tempfile, shutil

def main():
    p=argparse.ArgumentParser()
    p.add_argument("video"); p.add_argument("captions"); p.add_argument("output")
    p.add_argument("--start",type=float,required=True); p.add_argument("--end",type=float,required=True)
    p.add_argument("--accent",default="#FFFFFF"); p.add_argument("--crop",action="store_true")
    a=p.parse_args()
    if not 0 <= a.start < a.end or a.end-a.start > 180: p.error("invalid clip duration")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}",a.accent): p.error("invalid accent")
    src=pathlib.Path(a.video).resolve(); out=pathlib.Path(a.output).resolve()
    cap=pathlib.Path(a.captions).resolve()
    if cap.suffix.lower() not in (".srt",".ass"): p.error("SRT or ASS required")
    if not src.is_file() or not cap.is_file(): p.error("local input missing")
    if out.exists() or src==out: p.error("output already exists")
    rgb=a.accent[1:]; bgr=rgb[4:6]+rgb[2:4]+rgb[0:2]
    with tempfile.TemporaryDirectory() as tmp:
        name="captions"+cap.suffix.lower(); shutil.copyfile(cap,pathlib.Path(tmp)/name)
        if a.crop:
            vf="scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
        else:
            vf="scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1"
        sub="subtitles="+name
        if name.endswith(".srt"):
            sub+=":force_style='FontName=DejaVu Sans,FontSize=17,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,SecondaryColour=&H00"+bgr+",Outline=2,Alignment=2,MarginV=82,MarginL=25,MarginR=35'"
        subprocess.run(["ffmpeg","-nostdin","-n","-ss",str(a.start),"-i",str(src),"-t",str(a.end-a.start),"-vf",vf+","+sub,"-map","0:v:0","-map","0:a:0?","-r","30","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(out)],cwd=tmp,check=True)
if __name__=="__main__":
    main()
