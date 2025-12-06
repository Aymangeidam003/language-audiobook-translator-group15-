import os
import tempfile
import traceback

import streamlit as st
from gtts import gTTS
from googletrans import Translator
import speech_recognition as sr

def save_uploaded_to_temp(uploaded_file):
    """Save Streamlit uploaded file to a temporary file and return the path."""
    suffix = os.path.splitext(uploaded_file.name)[1]
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(uploaded_file.read())
    tmp.flush()
    tmp.close()
    return tmp.name

def safe_remove(path):
    try:
        os.remove(path)
    except Exception:
        pass


st.title("📚 Language Audiobook Translator")

uploaded_file = st.file_uploader("Upload your audiobook (wav or mp3)", type=["wav", "mp3"])
target_language = st.selectbox("Translate to:", ["en" "fr", "es", "de", "ha", "it","ar"], index=0)


MAX_BYTES = 200 * 1024 * 1024 

if uploaded_file:
    
    if uploaded_file.size > MAX_BYTES:
        st.error("File is too large — please upload a file smaller than 200 MB or split it into smaller chunks.")
    else:
        st.audio(uploaded_file, format='audio/mp3')

        if st.button("Convert & Translate"):
            temp_audio_path = None
            translated_audio_path = None
            progress = st.progress(0)

            #SAVES UPLOADED FILE TO TEMPORARY LOCATION

            try:
                with st.spinner("Saving uploaded file..."):
                    temp_audio_path = save_uploaded_to_temp(uploaded_file)
                progress.progress(10)

            # SPEECH TO TEXT
                recognizer = sr.Recognizer()
                try:
                    with st.spinner("Transcribing audio (speech -> text)..."):
                        with sr.AudioFile(temp_audio_path) as source:
                            audio_data = recognizer.record(source)  
                        text = recognizer.recognize_google(audio_data)
                    progress.progress(40)
                    st.success("✅ Transcription Complete")
                    st.text_area("Original Text", text, height=200)
                except sr.UnknownValueError:
                    st.error("Speech Recognition could not understand the audio. Try a clearer audio or shorter clip.")
                    raise
                except sr.RequestError as e:
                    st.error(f"Could not request results from the speech recognition service. Details: {e}")
                    raise

                #TRANSLATION

                translator = Translator()
                try:
                    with st.spinner("Translating text..."):
                        translated_text = translator.translate(text, dest=target_language).text
                    progress.progress(70)
                    st.success("✅ Translation Complete")
                    st.text_area("Translated Text", translated_text, height=200)
                
                #TRANSLATION ERROR HANDLING
                except Exception as e:
                    st.error("Translation failed. Check your network and the language code.")
                    st.write(f"Details: {e}")
                    raise

              # TEXT TO SPEECH
                try:
                    with st.spinner("Generating audio from translated text (text -> speech)..."):
                        tts = gTTS(translated_text, lang=target_language)
                       
                        tmp_tts = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                        translated_audio_path = tmp_tts.name
                        tmp_tts.close()
                       
                        tts.save(translated_audio_path)
                    progress.progress(95)
                    st.success("✅ Audio Generated")
                
                    st.audio(translated_audio_path, format='audio/mp3')
                    with open(translated_audio_path, "rb") as f:
                        audio_bytes = f.read()
                    st.download_button("Download Audio", data=audio_bytes, file_name="translated_audio.mp3", mime="audio/mpeg")
                    progress.progress(100)
                    st.success("✅ Process Complete")
                     
                    # TEXT TO SPEECH ERROR 
                except Exception as e:
                    st.error("Text-to-speech failed. gTTS may require network access and correct language code.")
                    st.write(f"Details: {e}")
                    raise


                # GLOBLAL EXCEPTION HANDLING
            except Exception as main_exc:
                traceback.print_exc()
               
                if not st.session_state.get("_error_shown", False):
                    st.session_state["_error_shown"] = True
                    st.warning("Processing stopped due to an error. See the messages above for details.")
           
           #CLEAN UP TEMP FILES 

            finally:
              
                if temp_audio_path:
                    safe_remove(temp_audio_path)
                if translated_audio_path:
                   
                    pass
                progress.empty()
