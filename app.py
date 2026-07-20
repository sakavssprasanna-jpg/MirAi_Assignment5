import streamlit as st
import google.generativeai as genai
import requests
import urllib.parse
import json
import random
import os
import time
import tempfile
from io import BytesIO
from gtts import gTTS
from fpdf import FPDF

# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="MirAI Visual Novel Engine",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# Premium Glassmorphic UI CSS
# ---------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Playfair+Display:ital,wght@0,600;1,400&display=swap');

:root {
    --bg-gradient: linear-gradient(135deg, #09070f 0%, #110e1b 50%, #050409 100%);
    --primary-gradient: linear-gradient(135deg, #bf55ec 0%, #f22613 100%);
    --accent-color: #bf55ec;
    --glow-color: rgba(191, 85, 236, 0.4);
}

/* App Background Override */
.stApp {
    background: linear-gradient(135deg, #09070f 0%, #110e1b 50%, #050409 100%) !important;
    color: #e5e1f0 !important;
    font-family: 'Outfit', sans-serif !important;
}

/* Sidebar Glassmorphism */
[data-testid="stSidebar"] {
    background-color: rgba(15, 12, 28, 0.75) !important;
    backdrop-filter: blur(25px) !important;
    -webkit-backdrop-filter: blur(25px) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.05) !important;
}

/* Glass cards for narrative scenes */
.scene-card {
    background: rgba(25, 20, 45, 0.4);
    backdrop-filter: blur(15px);
    -webkit-backdrop-filter: blur(15px);
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.07);
    padding: 28px;
    margin-bottom: 28px;
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.4);
    transition: transform 0.3s ease, border-color 0.3s ease;
}

.scene-card:hover {
    border-color: rgba(191, 85, 236, 0.3);
    box-shadow: 0 12px 45px rgba(191, 85, 236, 0.15);
}

/* Badge for Scene Index */
.scene-badge {
    background: linear-gradient(135deg, #bf55ec 0%, #f22613 100%);
    color: white;
    padding: 5px 14px;
    border-radius: 50px;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    display: inline-block;
    margin-bottom: 15px;
}

/* Font typography for visual novel dialogue/narration */
.story-text {
    font-family: 'Playfair Display', serif;
    font-size: 1.25rem !important;
    line-height: 1.75 !important;
    color: #f3f0fc;
    margin-bottom: 20px;
}

/* Hero container styling */
.hero-container {
    text-align: center;
    padding: 30px 0 15px 0;
    margin-bottom: 25px;
    background: radial-gradient(circle, rgba(191, 85, 236, 0.1) 0%, rgba(0, 0, 0, 0) 70%);
}

.hero-title {
    font-size: 3.2rem !important;
    font-weight: 700 !important;
    letter-spacing: 2px !important;
    margin-bottom: 0px !important;
    color: #ffffff;
    text-shadow: 0 0 30px rgba(191, 85, 236, 0.35);
}

.accent-text {
    background: linear-gradient(135deg, #bf55ec 0%, #f22613 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-subtitle {
    font-size: 1.05rem !important;
    color: #a49fc4 !important;
    letter-spacing: 1.8px !important;
    margin-top: 5px !important;
}

/* Modern styling for sidebar inputs */
.stSlider label, .stSelectbox label, .stTextArea label, .stCheckbox label, .stTextInput label {
    color: #bfaedc !important;
    font-weight: 600 !important;
    font-size: 13.5px !important;
    letter-spacing: 0.5px !important;
}

div[data-baseweb="select"], div[data-baseweb="input"] {
    background-color: rgba(255, 255, 255, 0.02) !important;
    border: 1px solid rgba(255, 255, 255, 0.06) !important;
    border-radius: 10px !important;
}

/* Custom styled Streamlit Buttons */
.stButton > button {
    background: rgba(255, 255, 255, 0.03) !important;
    color: #e5e1f0 !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 12px !important;
    padding: 12px 24px !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    width: 100%;
    backdrop-filter: blur(10px);
}

.stButton > button:hover {
    background: linear-gradient(135deg, #bf55ec 0%, #f22613 100%) !important;
    border-color: transparent !important;
    color: #ffffff !important;
    box-shadow: 0 5px 20px rgba(191, 85, 236, 0.4) !important;
    transform: translateY(-2px) !important;
}

.stButton > button:active {
    transform: translateY(1px) !important;
}

/* Primary/Action override buttons */
div.stDownloadButton > button {
    background: linear-gradient(135deg, #bf55ec 0%, #f22613 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 12px 24px !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    box-shadow: 0 4px 20px rgba(191, 85, 236, 0.3) !important;
    width: 100%;
}

div.stDownloadButton > button:hover {
    box-shadow: 0 8px 30px rgba(191, 85, 236, 0.5) !important;
    transform: translateY(-2px) !important;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------
def clean_json_response(text):
    """
    Cleans markdown formatting block code structures if returned by Gemini.
    """
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text

def get_stat_name(genre):
    """
    Returns custom survival status metrics based on the visual novel genre.
    """
    genre_stats = {
        "Fantasy": "HP (Hit Points)",
        "Sci-Fi": "Shield Integrity",
        "Cyberpunk": "Nanite Core Status",
        "Horror": "Sanity Level",
        "Mystery": "Observational Focus",
        "Apocalypse": "Survival Rations",
        "Romance": "Affection Index",
        "Historical": "Honor & Status"
    }
    return genre_stats.get(genre, "Health Meter")

# ---------------------------------------------------------
# APIs Integrations (Gemini, Pollinations, gTTS)
# ---------------------------------------------------------
def resolve_working_model(api_key, preferred_model="Auto (Best Available)"):
    """
    Queries genai.list_models() to find available models for the user's API key
    that support 'generateContent'. Falls back to a curated candidate list.
    """
    candidates = [
        "gemini-1.5-flash",
        "gemini-1.5-flash-8b",
        "gemini-2.0-flash",
        "gemini-1.5-pro",
        "gemini-2.5-flash",
        "gemini-pro"
    ]
    
    if preferred_model and preferred_model != "Auto (Best Available)":
        candidates = [preferred_model] + [c for c in candidates if c != preferred_model]
        
    try:
        genai.configure(api_key=api_key)
        available = []
        for m in genai.list_models():
            methods = getattr(m, "supported_generation_methods", [])
            if "generateContent" in methods:
                clean_name = m.name.replace("models/", "")
                available.append(clean_name)
        if available:
            for cand in candidates:
                if cand in available:
                    return cand
            return available[0]
    except Exception:
        pass

    return candidates[0] if candidates else "gemini-1.5-flash"

def send_gemini_message_with_fallback(api_key, prompt, genre, art_style, difficulty, selected_model_option):
    """
    Executes a Gemini generation call with dynamic fallback and retry logic.
    If the requested model encounters a 429 quota limit or 404 not found, it automatically
    switches to alternative candidate models (gemini-1.5-flash, gemini-1.5-flash-8b, etc.).
    """
    initial_pref = resolve_working_model(api_key, selected_model_option)
    candidate_list = [
        initial_pref,
        "gemini-1.5-flash",
        "gemini-1.5-flash-8b",
        "gemini-2.0-flash",
        "gemini-1.5-pro",
        "gemini-2.5-flash",
        "gemini-pro"
    ]
    
    # Remove duplicates preserving order
    seen = set()
    models_to_try = [x for x in candidate_list if not (x in seen or seen.add(x))]

    last_error = None
    genai.configure(api_key=api_key)

    for model_name in models_to_try:
        system_instruction = f"""You are the master dungeon master and narrator of a highly interactive multi-modal visual novel game.
The player will navigate a branching storyline.
Story Genre: {genre}
Art Style for illustrations: {art_style}
Game Difficulty: {difficulty}

Your tone should be highly immersive, narrative, and fitting the selected genre.
At each step, you must describe the scene, the consequences of the player's last choice, and present EXACTLY three diverse options for what they can do next.

CRITICAL: You must ALWAYS respond with ONLY a single valid JSON object.
Do NOT wrap the JSON in markdown blocks like ```json ... ```.
Do NOT include any text before or after the JSON.
Your entire response must be valid JSON parseable by python's `json.loads()`.

JSON Format:
{{
  "story_text": "A descriptive, engaging paragraph of the narrative.",
  "image_prompt": "A highly descriptive, cinematic illustration prompt portraying the current scene in the style of {art_style}.",
  "options": [
    "Choice One",
    "Choice Two",
    "Choice Three"
  ],
  "health_change": -10
}}

Ensure that 'health_change' is an integer between -30 and +15 representing the danger of the choice difficulty:
- Easy difficulty has mostly minor or positive health_change.
- Hard difficulty is highly hazardous, frequently applying negative health_change.
"""
        generation_config = {
            "response_mime_type": "application/json",
            "temperature": 0.8
        }

        # Attempt retries for transient quota or rate limits
        for attempt in range(2):
            try:
                model = genai.GenerativeModel(
                    model_name=model_name,
                    generation_config=generation_config,
                    system_instruction=system_instruction
                )
                
                if not st.session_state.gemini_chat or getattr(st.session_state, "active_model_name", None) != model_name:
                    st.session_state.gemini_chat = model.start_chat(history=[])
                    st.session_state.active_model_name = model_name

                response = st.session_state.gemini_chat.send_message(prompt)
                return response, model_name

            except Exception as e:
                last_error = e
                err_str = str(e).lower()

                # If Quota limit (429) or Rate Limit or Limit: 0, fallback to next model candidate
                if "429" in err_str or "quota" in err_str or "resourceexhausted" in err_str or "rate limit" in err_str or "limit: 0" in err_str:
                    if attempt == 0:
                        time.sleep(1.5)
                        continue
                    else:
                        st.toast(f"Quota limit reached for {model_name}. Attempting backup model...", icon="⚠️")
                        break
                elif "404" in err_str or "not found" in err_str or "models/" in err_str:
                    break
                else:
                    raise e

    if last_error:
        raise last_error

def generate_image_bytes(image_prompt, art_style):
    """
    Generates illustration via Pollinations AI. 
    Bypasses caching and logo constraints. Returns raw image bytes and endpoint URL.
    """
    try:
        full_prompt = f"{image_prompt}, in {art_style} style, cinematic composition, highly detailed"
        encoded_prompt = urllib.parse.quote(full_prompt)
        seed = random.randint(1, 999999)
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=640&height=360&seed={seed}&nologo=true"
        
        response = requests.get(url, timeout=20)
        if response.status_code == 200:
            return response.content, url
    except Exception:
        pass
    return None, None

def generate_audio_bytes(story_text):
    """
    Generates narrative audio byte payload using Google Text-to-Speech (gTTS).
    Utilizes a temporary mp3 file to read clean output bytes.
    """
    try:
        tts = gTTS(text=story_text, lang='en')
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp_path = tmp.name
            tts.save(tmp_path)
        with open(tmp_path, "rb") as f:
            audio_bytes = f.read()
        try:
            os.remove(tmp_path)
        except:
            pass
        return audio_bytes
    except Exception:
        return None

# ---------------------------------------------------------
# Exporters (TXT, PDF)
# ---------------------------------------------------------
def export_txt(story_history, genre, art_style):
    """
    Constructs a plain-text script log of the adventure.
    """
    lines = []
    lines.append("=========================================")
    lines.append("   MIRAI VISUAL NOVEL ADVENTURE SCRIPT   ")
    lines.append(f"   Genre: {genre} | Art Style: {art_style}")
    lines.append("=========================================\n")
    
    for scene in story_history:
        lines.append(f"SCENE {scene['scene_number']}")
        lines.append("-" * 30)
        lines.append(scene['story_text'])
        lines.append(f"\n[Visual Prompt: {scene['image_prompt']}]")
        if scene.get('selected_choice'):
            lines.append(f"\nSelected Action: > {scene['selected_choice']}")
        lines.append("\n" + "=" * 40 + "\n")
        
    return "\n".join(lines)

def export_pdf_bytes(story_history, genre, art_style):
    """
    Generates a beautifully styled PDF containing script details and visuals.
    """
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    # Title Header
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(191, 85, 236)
    pdf.cell(0, 15, "VISUAL NOVEL ADVENTURE BOOK", ln=True, align="C")
    
    pdf.set_font("Helvetica", "I", 11)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 10, f"Genre: {genre} | Art Style: {art_style} | Created with MirAI Engine", ln=True, align="C")
    pdf.ln(8)
    
    for scene in story_history:
        # Scene Title
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(0, 8, f"Scene {scene['scene_number']}", ln=True)
        pdf.ln(1)
        
        # Narrative Paragraph
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(70, 70, 70)
        # Replacing non-ascii smart quotes to prevent fpdf encoding crash
        sanitized_text = scene['story_text'].replace('“', '"').replace('”', '"').replace("’", "'").replace("‘", "'")
        pdf.multi_cell(0, 5, sanitized_text)
        pdf.ln(4)
        
        # Image
        if scene.get("image_bytes"):
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
                    tmp.write(scene["image_bytes"])
                    tmp_path = tmp.name
                
                # Render width scaled to A4 printable range (140mm wide)
                pdf.image(tmp_path, x=15, w=140)
                pdf.ln(6)
                
                try:
                    os.remove(tmp_path)
                except:
                    pass
            except Exception as e:
                pdf.set_font("Helvetica", "I", 8)
                pdf.set_text_color(220, 50, 50)
                pdf.cell(0, 5, f"[Visual rendering skipped in PDF: {str(e)}]", ln=True)
                pdf.ln(4)
        
        # User Choice
        if scene.get("selected_choice"):
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(191, 85, 236)
            pdf.cell(0, 6, f"👉 Action Chosen: {scene['selected_choice']}", ln=True)
            pdf.ln(8)
            
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        pdf.output(tmp.name)
        tmp_path = tmp.name
    with open(tmp_path, "rb") as f:
        pdf_bytes = f.read()
    try:
        os.remove(tmp_path)
    except:
        pass
    return pdf_bytes

# ---------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------
if "gemini_chat" not in st.session_state:
    st.session_state.gemini_chat = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "story_history" not in st.session_state:
    st.session_state.story_history = []
if "images" not in st.session_state:
    st.session_state.images = {}
if "audio" not in st.session_state:
    st.session_state.audio = {}
if "current_options" not in st.session_state:
    st.session_state.current_options = []
if "current_scene" not in st.session_state:
    st.session_state.current_scene = 0
if "selected_genre" not in st.session_state:
    st.session_state.selected_genre = "Fantasy"
if "selected_art_style" not in st.session_state:
    st.session_state.selected_art_style = "Photorealistic"
if "selected_difficulty" not in st.session_state:
    st.session_state.selected_difficulty = "Medium"
if "player_health" not in st.session_state:
    st.session_state.player_health = 100
if "animated_scenes" not in st.session_state:
    st.session_state.animated_scenes = set()

def reset_adventure():
    """
    Clears current story progression, chats, and galleries.
    """
    st.session_state.story_history = []
    st.session_state.chat_history = []
    st.session_state.gemini_chat = None
    st.session_state.current_scene = 0
    st.session_state.current_options = []
    st.session_state.player_health = 100
    st.session_state.images = {}
    st.session_state.audio = {}
    st.session_state.animated_scenes = set()

# ---------------------------------------------------------
# Sidebar UI: Story Settings
# ---------------------------------------------------------
st.sidebar.markdown("""
<div style="padding: 10px 0; border-bottom: 1px solid rgba(255, 255, 255, 0.05); margin-bottom: 20px;">
     <h2 style="font-size: 1.3rem; font-weight: 700; color: #ffffff; letter-spacing: 1.5px; margin:0;">📖 STORY CONFIG</h2>
     <p style="font-size: 0.75rem; color: #8c8b9a; margin: 3px 0 0 0;">Virtual novel parameters</p>
</div>
""", unsafe_allow_html=True)

# API Key config
api_key = st.sidebar.text_input(
    "Google Gemini API Key",
    type="password",
    value=os.environ.get("GEMINI_API_KEY", ""),
    placeholder="Enter API key to unlock engine..."
)

selected_model_option = st.sidebar.selectbox(
    "Gemini AI Model",
    ["Auto (Best Available)", "gemini-1.5-flash", "gemini-1.5-flash-8b", "gemini-2.0-flash", "gemini-1.5-pro", "gemini-2.5-flash", "gemini-pro"],
    index=0,
    help="Select AI model. 'Auto' dynamically selects available models for your API key and handles quota limits."
)

# Sidebar interactive novel controls
genre = st.sidebar.selectbox(
    "Story Genre",
    ["Fantasy", "Sci-Fi", "Cyberpunk", "Horror", "Mystery", "Apocalypse", "Romance", "Historical"],
    index=["Fantasy", "Sci-Fi", "Cyberpunk", "Horror", "Mystery", "Apocalypse", "Romance", "Historical"].index(st.session_state.selected_genre)
)
st.session_state.selected_genre = genre

art_style = st.sidebar.selectbox(
    "Art Style",
    ["Photorealistic", "Cyberpunk", "3D Render", "Anime", "Oil Painting", "Sketch", "Pixel Art", "Watercolor"],
    index=["Photorealistic", "Cyberpunk", "3D Render", "Anime", "Oil Painting", "Sketch", "Pixel Art", "Watercolor"].index(st.session_state.selected_art_style)
)
st.session_state.selected_art_style = art_style

difficulty = st.sidebar.selectbox(
    "Story Difficulty",
    ["Easy", "Medium", "Hard"],
    index=["Easy", "Medium", "Hard"].index(st.session_state.selected_difficulty)
)
st.session_state.selected_difficulty = difficulty

narration_enabled = st.sidebar.toggle("🔊 Narration Voice (gTTS)", value=True)
bg_music = st.sidebar.toggle("🎵 Ambient Music Loop (UI)", value=False)

if bg_music:
    st.sidebar.info("🎵 Soft ambient track active in background.")
    # Embedding simple looping audio
    st.sidebar.markdown("""
        <audio autoplay loop style="display:none;">
            <source src="https://www.soundhelix.com/examples/mp3/SoundHelix-Song-8.mp3" type="audio/mp3">
        </audio>
    """, unsafe_allow_html=True)

st.sidebar.markdown("<br>", unsafe_allow_html=True)
if st.sidebar.button("🔄 Restart Story", key="restart_btn", type="primary", use_container_width=True):
    reset_adventure()
    st.toast("Story initialized and cleared!", icon="🧹")
    st.rerun()

# ---------------------------------------------------------
# Main Interface Layout
# ---------------------------------------------------------
st.markdown("""
<div class="hero-container">
    <h1 class="hero-title">NOVEL<span class="accent-text">AI</span> ENGINE</h1>
    <p class="hero-subtitle">Interactive Multi-Modal Visual Novel Architect</p>
</div>
""", unsafe_allow_html=True)

# Check for API key validation
if not api_key:
    st.warning("🔑 Please enter a valid Google Gemini API Key in the sidebar to start your interactive adventure!")
    st.markdown("""
    <div class="scene-card" style="text-align: center; margin-top: 30px;">
        <h3>Awaiting Story Architect Setup...</h3>
        <p style="color:#a49fc4;">Once the API key is verified, the engine will dynamically generate custom choices, immersive story logs, high-fidelity visual illustrations via Pollinations AI, and speech narrations using gTTS.</p>
    </div>
    """, unsafe_allow_html=True)
else:
    # ---------------------------------------------------------
    # Core Game Engine Logic
    # ---------------------------------------------------------
    def process_choice(selected_choice):
        """
        Processes choice buttons. Sends input back to Gemini chat, parses response,
        generates scene assets (image, voice), and updates adventure logs.
        """
        if st.session_state.story_history:
            st.session_state.story_history[-1]["selected_choice"] = selected_choice
            
        with st.spinner("🔮 Mapping narrative destiny..."):
            try:
                response, active_model = send_gemini_message_with_fallback(
                    api_key, selected_choice, genre, art_style, difficulty, selected_model_option
                )
                
                raw_json = clean_json_response(response.text)
                data = json.loads(raw_json)
                
                story_text = data.get("story_text", "You continue forward into the unknown.")
                image_prompt = data.get("image_prompt", f"Continuing the adventure in {genre} style")
                options = data.get("options", [])
                health_change = data.get("health_change", 0)
                
                # Generate Media Visuals
                image_bytes, image_url = generate_image_bytes(image_prompt, art_style)
                if not image_bytes:
                    st.toast("Image server is busy, skipping visual...", icon="⚠️")
                else:
                    st.session_state.images[image_prompt] = image_bytes
                    
                # Generate Audio Narration
                audio_bytes = None
                if narration_enabled:
                    audio_bytes = generate_audio_bytes(story_text)
                    if audio_bytes:
                        st.session_state.audio[story_text] = audio_bytes
                        
                # Update Adventure States
                new_scene_num = len(st.session_state.story_history) + 1
                new_scene = {
                    "scene_number": new_scene_num,
                    "story_text": story_text,
                    "image_prompt": image_prompt,
                    "options": options,
                    "selected_choice": None,
                    "image_url": image_url,
                    "image_bytes": image_bytes,
                    "audio_bytes": audio_bytes,
                    "health_change": health_change
                }
                
                st.session_state.story_history.append(new_scene)
                st.session_state.current_scene = new_scene_num
                st.session_state.current_options = options
                
                # Calculate Health impact
                st.session_state.player_health = max(0, min(100, st.session_state.player_health + health_change))
                
                # Enforce Game Over constraints if health hits zero
                if st.session_state.player_health <= 0:
                    st.session_state.current_options = []
                    st.session_state.story_history[-1]["options"] = []
                    st.session_state.story_history[-1]["story_text"] += " Your journey ends here as you have succumbed to the peril."
                    
                st.rerun()
                
            except Exception as e:
                error_str = str(e)
                err_lower = error_str.lower()
                if "401" in error_str or "credentials" in err_lower or "access_token" in err_lower:
                    st.error("❌ **Authentication Error (401)**: The Google Gemini API key provided in the sidebar is invalid, unauthorized, or has expired. Please verify your API key setting in the sidebar. Note: Gemini API keys usually start with `AIzaSy`.")
                elif "429" in error_str or "quota" in err_lower or "resourceexhausted" in err_lower or "rate limit" in err_lower or "limit: 0" in err_lower:
                    st.error("""
                    ⚠️ **API Quota Exceeded / Rate Limit Error (429)**
                    
                    The model requested hit the free-tier quota limit on your Gemini API key.
                    
                    **Quick Fix Options:**
                    1. 🔄 **Switch AI Model:** Change the **Gemini AI Model** dropdown in the sidebar to `gemini-1.5-flash` or `gemini-1.5-flash-8b`.
                    2. ⏳ **Wait 60 Seconds:** Free-tier rate limits reset automatically every minute.
                    3. 🔑 **Use a New Key:** Create a new key at [Google AI Studio](https://aistudio.google.com/app/apikey).
                    """)
                elif "404" in error_str or "not found" in err_lower or "models/" in err_lower:
                    st.error("❌ **Model Not Found Error (404)**: The requested Gemini model is not supported for API version v1beta or your key. Please select a different model in the sidebar (e.g. `gemini-1.5-flash` or `gemini-1.5-flash-8b`) or set Gemini AI Model to `Auto (Best Available)`.")
                else:
                    st.error(f"Engine Generation Error: {error_str}")

    # Initialize first scene if empty
    if len(st.session_state.story_history) == 0:
        with st.spinner("🌌 Weaving introductory reality..."):
            try:
                intro_prompt = f"Begin a new visual novel. Provide the opening scene. Use {genre} genre, {art_style} art style, and difficulty {difficulty}."
                response, active_model = send_gemini_message_with_fallback(
                    api_key, intro_prompt, genre, art_style, difficulty, selected_model_option
                )
                
                raw_json = clean_json_response(response.text)
                data = json.loads(raw_json)
                
                story_text = data.get("story_text", "You awake at the genesis of your quest.")
                image_prompt = data.get("image_prompt", f"An epic introductory panorama of {genre} fantasy")
                options = data.get("options", ["Step forward", "Look around", "Stand ready"])
                health_change = data.get("health_change", 0)
                
                image_bytes, image_url = generate_image_bytes(image_prompt, art_style)
                if not image_bytes:
                    st.toast("Image server is busy, skipping visual...", icon="⚠️")
                else:
                    st.session_state.images[image_prompt] = image_bytes
                    
                audio_bytes = None
                if narration_enabled:
                    audio_bytes = generate_audio_bytes(story_text)
                    if audio_bytes:
                        st.session_state.audio[story_text] = audio_bytes
                        
                new_scene = {
                    "scene_number": 1,
                    "story_text": story_text,
                    "image_prompt": image_prompt,
                    "options": options,
                    "selected_choice": None,
                    "image_url": image_url,
                    "image_bytes": image_bytes,
                    "audio_bytes": audio_bytes,
                    "health_change": health_change
                }
                
                st.session_state.story_history.append(new_scene)
                st.session_state.current_scene = 1
                st.session_state.current_options = options
                st.session_state.player_health = max(0, min(100, 100 + health_change))
                st.rerun()
                
            except Exception as e:
                error_str = str(e)
                err_lower = error_str.lower()
                if "401" in error_str or "credentials" in err_lower or "access_token" in err_lower:
                    st.error("❌ **Authentication Error (401)**: The Google Gemini API key provided in the sidebar is invalid, unauthorized, or has expired. Please verify your API key setting in the sidebar. Note: Gemini API keys usually start with `AIzaSy`.")
                elif "429" in error_str or "quota" in err_lower or "resourceexhausted" in err_lower or "rate limit" in err_lower or "limit: 0" in err_lower:
                    st.error("""
                    ⚠️ **API Quota Exceeded / Rate Limit Error (429)**
                    
                    The model requested hit the free-tier quota limit on your Gemini API key.
                    
                    **Quick Fix Options:**
                    1. 🔄 **Switch AI Model:** Change the **Gemini AI Model** dropdown in the sidebar to `gemini-1.5-flash` or `gemini-1.5-flash-8b`.
                    2. ⏳ **Wait 60 Seconds:** Free-tier rate limits reset automatically every minute.
                    3. 🔑 **Use a New Key:** Create a new key at [Google AI Studio](https://aistudio.google.com/app/apikey).
                    """)
                elif "404" in error_str or "not found" in err_lower or "models/" in err_lower:
                    st.error("❌ **Model Not Found Error (404)**: The requested Gemini model is not supported for API version v1beta or your key. Please select a different model in the sidebar (e.g. `gemini-1.5-flash` or `gemini-1.5-flash-8b`) or set Gemini AI Model to `Auto (Best Available)`.")
                else:
                    st.error(f"Engine Initialization Error: {error_str}")

    # ---------------------------------------------------------
    # Render Dashboard Stats
    # ---------------------------------------------------------
    col_stat1, col_stat2, col_stat3 = st.columns(3)
    with col_stat1:
        stat_name = get_stat_name(genre)
        h_val = st.session_state.player_health
        st.metric(label=f"🛡️ {stat_name}", value=f"{h_val}%")
        st.progress(h_val / 100.0)
    with col_stat2:
        st.metric(label="🎬 Scene Progression", value=f"Scene {st.session_state.current_scene}")
    with col_stat3:
        st.metric(label="🎭 Theme & Style", value=f"{genre} ({art_style})")

    st.markdown("<br>", unsafe_allow_html=True)

    # ---------------------------------------------------------
    # Render Timeline Story Scenes
    # ---------------------------------------------------------
    for idx, scene in enumerate(st.session_state.story_history):
        is_latest = (idx == len(st.session_state.story_history) - 1)
        
        st.markdown('<div class="scene-card">', unsafe_allow_html=True)
        
        # Health change badge indicators
        h_change = scene.get("health_change", 0)
        h_badge = ""
        if h_change != 0:
            color = "#ff4757" if h_change < 0 else "#2ed573"
            sign = "+" if h_change > 0 else ""
            h_badge = f'<span style="background: {color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; margin-left: 10px; font-weight: bold;">{sign}{h_change} {get_stat_name(genre)}</span>'
            
        st.markdown(f"""
            <div style="display: flex; align-items: center; justify-content: space-between;">
                <div class="scene-badge">Scene {scene['scene_number']}</div>
                <div>{h_badge}</div>
            </div>
        """, unsafe_allow_html=True)
        
        # Display image
        if scene.get("image_bytes"):
            st.image(scene["image_bytes"], use_container_width=True)
        elif scene.get("image_url"):
            st.image(scene["image_url"], use_container_width=True)
            
        # Display story text with typing simulation for newest scenes
        story_content = scene["story_text"]
        if is_latest and scene["scene_number"] not in st.session_state.animated_scenes:
            st.markdown('<div class="story-text">', unsafe_allow_html=True)
            def stream_text():
                for word in story_content.split(" "):
                    yield word + " "
                    time.sleep(0.03)
            st.write_stream(stream_text)
            st.markdown('</div>', unsafe_allow_html=True)
            st.session_state.animated_scenes.add(scene["scene_number"])
        else:
            st.markdown(f'<div class="story-text">{story_content}</div>', unsafe_allow_html=True)
            
        # Display audio replay player
        if scene.get("audio_bytes"):
            autoplay = is_latest and narration_enabled
            st.audio(scene["audio_bytes"], format="audio/mp3", autoplay=autoplay)
            
        # Action Taken overlay for history log
        if not is_latest and scene.get("selected_choice"):
            st.markdown(f"""
                <div style="margin-top: 15px; padding: 12px 18px; background: rgba(191, 85, 236, 0.08); border-left: 4px solid #bf55ec; border-radius: 8px;">
                    <strong>👉 Decision:</strong> {scene['selected_choice']}
                </div>
            """, unsafe_allow_html=True)
            
        st.markdown('</div>', unsafe_allow_html=True)

    # ---------------------------------------------------------
    # Render Options & Choices
    # ---------------------------------------------------------
    if st.session_state.player_health <= 0:
        st.error("💀 **Game Over! Your survival points reached zero.**")
        if st.button("🔄 Start New Adventure", key="game_over_reset", type="primary"):
            reset_adventure()
            st.rerun()
    elif not st.session_state.current_options:
        st.success("🎉 **Victory! You have successfully completed this narrative path.**")
        if st.button("🔄 Start New Adventure", key="victory_reset", type="primary"):
            reset_adventure()
            st.rerun()
    else:
        st.markdown("### Make Your Choice:")
        
        # Display interactive button columns
        choice_cols = st.columns(3)
        for idx, option in enumerate(st.session_state.current_options):
            with choice_cols[idx]:
                # Dynamic labels indicating keyboard friendly navigation
                btn_label = f"[{idx+1}] {option}"
                if st.button(btn_label, key=f"btn_opt_{idx}"):
                    process_choice(option)

        # Keyboard Navigation input
        st.markdown("---")
        col_kbd_1, col_kbd_2 = st.columns([2, 3])
        with col_kbd_1:
            kbd_choice = st.text_input("⌨️ Keyboard Mode (Type 1, 2, or 3 and hit Enter):", value="", key="kbd_nav_val")
            if kbd_choice:
                if kbd_choice in ["1", "2", "3"]:
                    idx_val = int(kbd_choice) - 1
                    if idx_val < len(st.session_state.current_options):
                        chosen_opt = st.session_state.current_options[idx_val]
                        st.session_state.kbd_nav_val = "" # Clear input
                        process_choice(chosen_opt)
                else:
                    st.toast("Invalid input. Enter 1, 2, or 3.", icon="⚠️")

    # ---------------------------------------------------------
    # Expandable Story Log & Image Gallery (Additional Features)
    # ---------------------------------------------------------
    st.markdown("<br><br>", unsafe_allow_html=True)
    with st.expander("🛠️ Adventure Console & Story Analytics", expanded=False):
        tab_log, tab_gallery, tab_prompts, tab_exports = st.tabs([
            "📜 Story Log", 
            "🖼️ Image Gallery", 
            "🔑 Prompt History", 
            "📥 Export & Downloads"
        ])
        
        with tab_log:
            st.markdown("### Choice and Narrative Tree Timeline")
            for scene in st.session_state.story_history:
                st.markdown(f"**Scene {scene['scene_number']}:** {scene['story_text'][:120]}...")
                if scene.get('selected_choice'):
                    st.markdown(f"↳ *Decision taken:* `{scene['selected_choice']}`")
                    
        with tab_gallery:
            st.markdown("### Collected Illustrations")
            gallery_cols = st.columns(4)
            for idx, scene in enumerate(st.session_state.story_history):
                if scene.get("image_bytes"):
                    with gallery_cols[idx % 4]:
                        st.image(scene["image_bytes"], caption=f"Scene {scene['scene_number']}", use_container_width=True)
                        
        with tab_prompts:
            st.markdown("### Pollinations AI Rendering Prompts")
            for scene in st.session_state.story_history:
                st.markdown(f"**Scene {scene['scene_number']} prompt:**")
                st.code(scene["image_prompt"], language="text")
                
        with tab_exports:
            st.markdown("### Export Adventure Log")
            
            script_text = export_txt(st.session_state.story_history, genre, art_style)
            
            # Displays readable markdown script for easy copy pasting
            st.markdown("**Copy Story script code block:**")
            st.code(script_text, language="markdown")
            
            export_cols = st.columns(2)
            with export_cols[0]:
                st.download_button(
                    label="📥 Download TXT Script",
                    data=script_text,
                    file_name=f"novel_story_{genre.lower()}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            with export_cols[1]:
                # Wrap PDF compilation inside exception handling
                try:
                    pdf_payload = export_pdf_bytes(st.session_state.story_history, genre, art_style)
                    st.download_button(
                        label="📥 Download Styled PDF (with Images)",
                        data=pdf_payload,
                        file_name=f"novel_story_{genre.lower()}.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                except Exception as ex:
                    st.error(f"Failed to compile PDF document: {str(ex)}")
