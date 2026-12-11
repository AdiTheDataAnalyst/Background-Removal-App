import io, zipfile, time
from pathlib import Path
import streamlit as st
from PIL import Image, ImageFilter, ImageEnhance
from rembg import remove, new_session

st.set_page_config(page_title="PixelCut Studio", page_icon="✂️", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { --ink:#172033; --muted:#748096; --accent:#7457ff; --line:#e9eaf2; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background: radial-gradient(ellipse at 85% 0%, #eeeaff 0%, transparent 34%), #f7f8fc; color:var(--ink); }
.block-container { padding-top:2rem; max-width:1440px; }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.04em; }
.hero { padding:28px 32px; border-radius:24px; color:white; background:linear-gradient(115deg,#211b46,#4431a7 60%,#866aff); box-shadow:0 18px 50px #4634a526; margin-bottom:22px; }
.hero small { color:#d5ceff; letter-spacing:.14em; font-weight:700; text-transform:uppercase; }
.hero h1 { color:white; font-size:2.55rem; margin:.3rem 0; }
.hero p { color:#e5e1ff; margin:0; max-width:680px; }
.panel { background:white; border:1px solid var(--line); border-radius:18px; padding:18px 20px; box-shadow:0 8px 28px #28304b08; }
.metric { background:white; border:1px solid var(--line); border-radius:16px; padding:14px 16px; }
.metric b { font-size:1.35rem; font-family:'Space Grotesk'; }
.metric span { display:block; color:var(--muted); font-size:.8rem; margin-top:3px; }
div[data-testid="stFileUploader"] { background:white; border:1px dashed #b8b1e8; border-radius:16px; padding:12px; }
.stButton>button, .stDownloadButton>button { border-radius:12px; font-weight:700; min-height:2.8rem; }
.stButton>button[kind="primary"] { background:linear-gradient(110deg,#6548ed,#8a6cff); border:0; }
section[data-testid="stSidebar"] { background:#fff; border-right:1px solid var(--line); }
div[data-testid="stTabs"] button { font-weight:700; }
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
 <small>CREATIVE IMAGE WORKSPACE</small>
 <h1>PixelCut Studio <span style="font-size:1.8rem">✦</span></h1>
 <p>Remove backgrounds, refine transparent edges, and create polished product or profile images — all from one workspace.</p>
</div>
""", unsafe_allow_html=True)

@st.cache_resource
def get_session(model):
    return new_session(model)

def open_image(data):
    im = Image.open(io.BytesIO(data))
    if im.mode == "RGBA":
        return im
    return im.convert("RGB")

def to_png(im):
    b = io.BytesIO()
    im.save(b, format="PNG", optimize=True)
    return b.getvalue()

def contain_bg(fg, color):
    bg = Image.new("RGBA", fg.size, color)
    bg.alpha_composite(fg)
    return bg

def checkerboard(size, cell=18):
    w,h=size
    bg=Image.new("RGB",(w,h),(245,246,250))
    from PIL import ImageDraw
    d=ImageDraw.Draw(bg)
    for y in range(0,h,cell):
        for x in range(0,w,cell):
            if (x//cell+y//cell)%2==0: d.rectangle((x,y,x+cell-1,y+cell-1),fill=(226,229,237))
    return bg

def preview_on_checker(im):
    bg=checkerboard(im.size).convert("RGBA")
    bg.alpha_composite(im)
    return bg.convert("RGB")

with st.sidebar:
    st.markdown("### ⚙️ Workspace")
    model = st.selectbox("AI model", ["u2net", "u2netp", "isnet-general-use"], index=0,
        help="u2net is a strong general-purpose default. u2netp is smaller and faster.")
    max_side = st.select_slider("Processing resolution", options=[1024, 1500, 2000, 2500, 3000], value=2000)
    st.caption("The first run downloads the selected model weights.")
    st.divider()
    st.markdown("**Quick tips**")
    st.caption("• Use a clear subject with good contrast.\n\n• PNG preserves transparency.\n\n• Try edge refinement for fine hair or fur.")

uploads = st.file_uploader("Drop images here or browse files", type=["png","jpg","jpeg","webp"], accept_multiple_files=True,
                           help="Upload one image or a batch. Images stay in this local app session.")
if not uploads:
    st.markdown("""
    <div class="panel" style="text-align:center;padding:42px 20px;margin-top:16px">
      <div style="font-size:42px">🪄</div><h3>Start with an image</h3>
      <p style="color:#748096">Upload a portrait, product photo, pet, or any image with a subject.</p>
      <p style="color:#9aa3b3;font-size:.82rem">PNG · JPG · JPEG · WEBP</p>
    </div>""", unsafe_allow_html=True)
    st.stop()

if "results" not in st.session_state: st.session_state.results = {}
active_names = [u.name for u in uploads]
selected = st.selectbox("Current image", active_names, label_visibility="collapsed") if len(uploads)>1 else active_names[0]
upload = next(u for u in uploads if u.name == selected)
raw = upload.getvalue()

try:
    original = open_image(raw)
except Exception as e:
    st.error(f"Could not open this image: {e}")
    st.stop()

if max(original.size) > max_side:
    scale=max_side/max(original.size)
    working=original.resize((int(original.width*scale),int(original.height*scale)),Image.Resampling.LANCZOS)
else:
    working=original.copy()

top1,top2,top3 = st.columns(3)
with top1: st.markdown(f'<div class="metric"><b>{len(uploads)}</b><span>Image(s) uploaded</span></div>',unsafe_allow_html=True)
with top2: st.markdown(f'<div class="metric"><b>{original.width:,} × {original.height:,}</b><span>Selected image dimensions</span></div>',unsafe_allow_html=True)
with top3: st.markdown(f'<div class="metric"><b>{len(raw)/1024/1024:.2f} MB</b><span>Source file size</span></div>',unsafe_allow_html=True)
st.write("")

if selected not in st.session_state.results:
    if st.button("✂️  Remove background", type="primary", use_container_width=True):
        bar=st.progress(0, text="Preparing image…")
        try:
            bar.progress(15,text="Loading AI segmentation model…")
            session=get_session(model)
            bar.progress(40,text="Detecting subject and creating mask…")
            started=time.time()
            result=remove(working.convert("RGBA"), session=session)
            result=result.convert("RGBA")
            st.session_state.results[selected]={"image":result,"seconds":time.time()-started}
            bar.progress(100,text="Background removed!")
            st.rerun()
        except Exception as e:
            st.error(f"Processing failed: {e}")
            st.info("Try a smaller image or select the u2netp model.")
else:
    result=st.session_state.results[selected]["image"]
    tab_edit,tab_batch,tab_info=st.tabs(["✨ Edit & export","📦 Batch export","ⓘ About"])
    with tab_edit:
        left,right=st.columns(2, gap="large")
        with left:
            st.markdown("#### Original")
            st.image(original, use_container_width=True)
        with right:
            st.markdown("#### Transparent result")
            st.image(preview_on_checker(result), use_container_width=True)
        st.caption(f"AI processing time: {st.session_state.results[selected]['seconds']:.2f}s · Transparent PNG output")
        st.divider()
        st.markdown("### Make it yours")
        a,b,c=st.columns(3)
        with a:
            background_mode=st.selectbox("Background",["Transparent","Solid colour","Blur original","Custom image"])
        with b:
            edge=st.slider("Edge refinement",0,5,1,help="Light smoothing can soften jagged mask edges.")
        with c:
            shadow=st.checkbox("Add soft shadow",value=False)
        color= "#ffffff"
        bg_upload=None
        if background_mode=="Solid colour":
            color=st.color_picker("Choose background colour","#ffffff")
        if background_mode=="Custom image":
            bg_upload=st.file_uploader("Choose replacement background",type=["png","jpg","jpeg","webp"],key="bg")
        edited=result.copy()
        if edge:
            alpha=edited.getchannel("A").filter(ImageFilter.GaussianBlur(radius=edge*.35))
            edited.putalpha(alpha)
        if shadow:
            alpha=edited.getchannel("A").filter(ImageFilter.GaussianBlur(12))
            shadow_layer=Image.new("RGBA",edited.size,(20,25,40,0)); shadow_layer.putalpha(alpha.point(lambda p:int(p*.28)))
            canvas=Image.new("RGBA",edited.size,(0,0,0,0)); canvas.alpha_composite(shadow_layer,(0,7)); canvas.alpha_composite(edited)
            edited=canvas
        if background_mode=="Solid colour":
            rgb=tuple(int(color[i:i+2],16) for i in (1,3,5))
            edited=contain_bg(edited,(*rgb,255))
        elif background_mode=="Blur original":
            bg=original.convert("RGB").resize(edited.size).filter(ImageFilter.GaussianBlur(18)).convert("RGBA")
            bg.alpha_composite(edited); edited=bg
        elif background_mode=="Custom image" and bg_upload:
            bg=Image.open(bg_upload).convert("RGB").resize(edited.size,Image.Resampling.LANCZOS).convert("RGBA")
            bg.alpha_composite(edited); edited=bg
        st.markdown("#### Preview")
        st.image(preview_on_checker(edited) if background_mode=="Transparent" else edited, use_container_width=True)
        filename=Path(selected).stem
        st.download_button("⬇️  Download PNG",to_png(edited),file_name=f"{filename}_pixelcut.png",mime="image/png",type="primary",use_container_width=True)
        if st.button("↻ Process this image again",use_container_width=True):
            del st.session_state.results[selected]; st.rerun()
    with tab_batch:
        st.markdown("### Process every uploaded image")
        st.caption("Batch processing uses the selected AI model and exports transparent PNGs in one ZIP.")
        if st.button("Build batch ZIP",type="primary"):
            progress=st.progress(0,text="Starting batch…")
            archive=io.BytesIO()
            try:
                session=get_session(model)
                with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as zf:
                    for i,item in enumerate(uploads):
                        im=open_image(item.getvalue())
                        scale=min(1,max_side/max(im.size))
                        if scale<1: im=im.resize((int(im.width*scale),int(im.height*scale)),Image.Resampling.LANCZOS)
                        out=remove(im.convert("RGBA"),session=session).convert("RGBA")
                        zf.writestr(f"{Path(item.name).stem}_transparent.png",to_png(out))
                        progress.progress((i+1)/len(uploads),text=f"Processed {i+1} of {len(uploads)}")
                st.session_state.batch_zip=archive.getvalue()
                st.success("Your batch is ready.")
            except Exception as e: st.error(f"Batch failed: {e}")
        if "batch_zip" in st.session_state:
            st.download_button("⬇️ Download all results (.zip)",st.session_state.batch_zip,"pixelcut_batch.zip","application/zip",use_container_width=True)
    with tab_info:
        st.markdown("""
        **PixelCut Studio** is a local-first image editing app inspired by the simple upload → remove → download workflow in the reference project.

        **What's added**
        - Multiple image uploads and batch ZIP export
        - Three selectable segmentation models
        - Transparent PNG preview with checkerboard
        - Solid, blurred, and custom background replacement
        - Edge smoothing and optional soft shadow
        - Resolution controls and processing feedback

        **Privacy:** image processing runs in your local Python app. The AI model weights are downloaded on first use; uploaded images are not sent to a hosted image-removal API.
        """)
