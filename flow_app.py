import streamlit as st
import subprocess
import tempfile
import os
import asyncio
import edge_tts

st.set_page_config(page_title="Flow Видео Монтажёр", page_icon="🎬", layout="centered")

st.title("🎬 Google Flow Видео Монтажёр")
st.write("Қисқа видео клипларни бирлаштириш, сценарий асосида автоматик овоз (TTS), фон мусиқаси ва субтитр қўшиш учун 100% бепул веб-илова.")

# 1. Овоз созламалари
VOICES = {
    "Ўзбекча (Эркак - Сардор)": "uz-UZ-SardorNeural",
    "Ўзбекча (Аёл - Мадина)": "uz-UZ-MadinaNeural",
    "Русча (Эркак - Дмитрий)": "ru-RU-DmitryNeural",
    "Русча (Аёл - Светлана)": "ru-RU-SvetlanaNeural",
    "Инглизча (Эркак - Christopher)": "en-US-ChristopherNeural",
    "Инглизча (Аёл - Aria)": "en-US-AriaNeural",
}

# 2. Файлларни юклаш
videos = st.file_uploader(
    "1. Google Flow видео клипларини кетма-кет танланг (MP4):",
    type=["mp4", "mov", "mkv"],
    accept_multiple_files=True
)

script_text = st.text_area(
    "2. Сценарий матнини киритинг (овоз ва субтитр шу матндан яратилади):",
    height=150,
    placeholder="Масалан: Ирода кучсиз эмас, одат кучли. Ҳар куни кичик қадам ташланг..."
)

bg_music_file = st.file_uploader(
    "3. Фон мусиқасини юкланг (ихтиёрий, MP3/WAV/M4A):",
    type=["mp3", "wav", "m4a"]
)

col1, col2 = st.columns(2)
with col1:
    selected_voice_name = st.selectbox("Овоз тури:", list(VOICES.keys()))
    voice_rate = st.slider("Овоз тезлиги (%):", min_value=-30, max_value=30, value=0, step=5)
    music_volume = st.slider("Фон мусиқа овози (%):", min_value=5, max_value=100, value=15, step=5)
with col2:
    output_format = st.selectbox("Видео формати:", ["Оригинал", "1080x1920 (Reels/Shorts)", "1920x1080 (YouTube)"])
    font_size = st.number_input("Субтитр шрифт ўлчами:", min_value=14, max_value=42, value=22)

add_subtitles = st.checkbox("Субтитрни видео устига автоматик ёзиш", value=True)
sync_to_audio = st.checkbox("Видео давомийлигини овозга мослаштириш (кесиш)", value=True)

# Ёрдамчи функция: edge-tts орқали овоз ва SRT субтитр яратиш
async def generate_tts_and_srt(text, voice, rate_str, audio_out, srt_out):
    communicate = edge_tts.Communicate(text, voice, rate=rate_str)
    submaker = edge_tts.SubMaker()
    with open(audio_out, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                submaker.create_sub((chunk["offset"], chunk["duration"]), chunk["text"])
    
    with open(srt_out, "w", encoding="utf-8") as sf:
        sf.write(submaker.generate_subs())

if st.button("🚀 Тайёр видеони йиғиш", type="primary"):
    if not videos:
        st.warning("Илтимос, камида 1 та видео клип юкланг!")
    elif not script_text.strip():
        st.warning("Илтимос, сценарий матнини киритинг!")
    else:
        with st.spinner("Овоз, субтитр яратилмоқда ва видеолар монтаж қилинмоқда..."):
            with tempfile.TemporaryDirectory() as tmpdir:
                try:
                    # 1-қадам: Клипларни бирлаштириш
                    list_path = os.path.join(tmpdir, "list.txt")
                    with open(list_path, "w", encoding="utf-8") as f:
                        for i, vid in enumerate(videos):
                            vid_path = os.path.join(tmpdir, f"clip_{i}.mp4")
                            with open(vid_path, "wb") as vf:
                                vf.write(vid.read())
                            f.write(f"file '{vid_path}'\n")

                    merged_path = os.path.join(tmpdir, "merged.mp4")
                    cmd_concat = [
                        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                        "-i", list_path,
                        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                        "-an",
                        merged_path
                    ]
                    subprocess.run(cmd_concat, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

                    # 2-қадам: Сценарийдан овоз (MP3) ва субтитр (SRT) яратиш
                    voice_path = os.path.join(tmpdir, "voiceover.mp3")
                    srt_path = os.path.join(tmpdir, "subs.srt")
                    voice_code = VOICES[selected_voice_name]
                    rate_str = f"{voice_rate:+d}%"

                    asyncio.run(generate_tts_and_srt(script_text.strip(), voice_code, rate_str, voice_path, srt_path))

                    # 3-қадам: Агар фон мусиқаси юкланган бўлса, уни овоз билан аралаштириш
                    final_audio_path = voice_path
                    if bg_music_file is not None:
                        music_ext = os.path.splitext(bg_music_file.name)[1] or ".mp3"
                        bg_path = os.path.join(tmpdir, f"bg_music{music_ext}")
                        with open(bg_path, "wb") as mf:
                            mf.write(bg_music_file.read())

                        mixed_audio_path = os.path.join(tmpdir, "mixed_audio.mp3")
                        vol_factor = music_volume / 100.0
                        # Диктор овози тўлиқ (1.0), фон мусиқаси пасайтирилган ҳолда ва мусиқа қисқа бўлса такрорланади (-stream_loop -1)
                        cmd_mix = [
                            "ffmpeg", "-y",
                            "-i", voice_path,
                            "-stream_loop", "-1", "-i", bg_path,
                            "-filter_complex",
                            f"[1:a]volume={vol_factor}[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                            "-map", "[aout]",
                            "-c:a", "libmp3lame", "-b:a", "192k",
                            mixed_audio_path
                        ]
                        subprocess.run(cmd_mix, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        final_audio_path = mixed_audio_path

                    # 4-қадам: Видео + Овоз + Формат + Субтитрни бирлаштириш
                    final_path = os.path.join(tmpdir, "final_video.mp4")
                    filters = []

                    if output_format == "1080x1920 (Reels/Shorts)":
                        filters.append("scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2")
                    elif output_format == "1920x1080 (YouTube)":
                        filters.append("scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2")

                    if add_subtitles and os.path.exists(srt_path) and os.path.getsize(srt_path) > 0:
                        escaped_srt = srt_path.replace("\\", "/").replace(":", "\\:")
                        filters.append(
                            f"subtitles='{escaped_srt}':force_style='FontSize={font_size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=30'"
                        )

                    cmd_final = ["ffmpeg", "-y", "-i", merged_path, "-i", final_audio_path]

                    if filters:
                        cmd_final.extend(["-vf", ",".join(filters)])

                    cmd_final.extend([
                        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                        "-c:a", "aac", "-b:a", "192k",
                        "-map", "0:v:0", "-map", "1:a:0"
                    ])

                    if sync_to_audio:
                        cmd_final.append("-shortest")

                    cmd_final.append(final_path)
                    subprocess.run(cmd_final, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

                    # Натижани кўрсатиш
                    with open(final_path, "rb") as out_f:
                        video_bytes = out_f.read()

                    st.success("✅ Тайёр! Видео, овоз, фон мусиқаси ва субтитрлар муваффақиятли бирлаштирилди.")
                    st.video(video_bytes)

                    col_dl1, col_dl2 = st.columns(2)
                    with col_dl1:
                        st.download_button(
                            label="⬇️ Тайёр видеони юклаб олиш (MP4)",
                            data=video_bytes,
                            file_name="flow_tayyor_video.mp4",
                            mime="video/mp4"
                        )
                    with col_dl2:
                        with open(srt_path, "rb") as srt_f:
                            st.download_button(
                                label="📄 Субтитр файлини олиш (.SRT)",
                                data=srt_f.read(),
                                file_name="subtitr.srt",
                                mime="text/plain"
                            )

                except subprocess.CalledProcessError as e:
                    st.error("FFmpeg хатолиги юз берди:")
                    st.code(e.stderr.decode("utf-8", errors="ignore"))
                except Exception as e:
                    st.error(f"Хатолик: {e}")
