import streamlit as st
from cryptography.fernet import Fernet
from deepface import DeepFace
import cv2
import numpy as np
from PIL import Image

@st.cache_resource
def preload_ai_model():
    # A silent dummy call to force DeepFace to load the model into memory at startup
    try:
        DeepFace.analyze(np.zeros((224, 224, 3), dtype=np.uint8), actions=['emotion'], enforce_detection=False)
    except Exception:
        pass
    return True

# Call it before the UI loads
preload_ai_model()

# --- 1. ENCRYPTION ENGINE ---
class EmotionVault:
    @staticmethod
    def generate_key():
        return Fernet.generate_key()

    @staticmethod
    def encrypt_message(message, key):
        f = Fernet(key)
        return f.encrypt(message.encode()).decode()

    @staticmethod
    def decrypt_message(encrypted_message, key):
        try:
            # Move Fernet(key) INSIDE the try block so it catches formatting errors!
            f = Fernet(key)
            return f.decrypt(encrypted_message.encode()).decode()
        except ValueError:
            # This catches if the key is the wrong length or has missing characters
            return None
        except Exception:
            # This catches if the key is correct format, but the wrong password entirely
            return None

# --- 2. AI VISION ENGINE ---
def analyze_emotion(image_file):
    try:
        # Convert Streamlit image to OpenCV format
        image = Image.open(image_file)
        img_array = np.array(image)
        
        # DeepFace analysis (enforce_detection=False prevents crashes if face is slightly off-center)
        result = DeepFace.analyze(img_array, actions=['emotion'], enforce_detection=False)
        
        # DeepFace returns a list if multiple faces are found, we grab the first one
        if isinstance(result, list):
            result = result[0]
            
        return result['dominant_emotion'], result.get('emotion', {})
    except Exception as e:
        return None, {}

# --- 3. STREAMLIT UI ---
st.set_page_config(page_title="Emotion-Aware Vault", layout="centered")
st.title("🧠 Emotion-Aware Encryption Vault")
st.write("Lock your data. Unlock it with your feelings.")

# Tabs for clean UI
tab1, tab2 = st.tabs(["🔒 Encrypt Data", "🔓 Decrypt Data"])

with tab1:
    st.subheader("Create a Secure Message")
    secret_text = st.text_area("Enter your secret message:")
    target_emotion = st.selectbox("Select the emotion required to unlock this:", 
                                  ['happy', 'neutral', 'sad', 'angry', 'surprise'])
    
    if st.button("Encrypt Message"):
        if secret_text:
            # Generate key and encrypt
            key = EmotionVault.generate_key()
            encrypted_text = EmotionVault.encrypt_message(secret_text, key)
            
            st.success("Message Encrypted Successfully!")
            st.warning("⚠️ SAVE THIS DATA TO DECRYPT LATER:")
            st.code(f"Target Emotion: {target_emotion}")
            st.code(f"Key: {key.decode()}")
            st.code(f"Encrypted Message: {encrypted_text}")
        else:
            st.error("Please enter a message to encrypt.")

with tab2:
    st.subheader("Unlock a Message")
    input_encrypted_text = st.text_area("Paste the Encrypted Message here:")
    input_key = st.text_input("Paste your Decryption Key here:")
    required_emotion = st.selectbox("What emotion is required?", 
                                    ['happy', 'neutral', 'sad', 'angry', 'surprise'])
    
    st.write("📸 **Face Scan Verification**")
    camera_photo = st.camera_input("Snap a photo showing the required emotion to decrypt")
    
    if camera_photo and input_encrypted_text and input_key:
        with st.spinner("Analyzing emotion..."):
            detected_emotion, confidence_scores = analyze_emotion(camera_photo)
        
        if detected_emotion.lower() == required_emotion.lower():
            st.success(f"✅ Emotion Matched: {detected_emotion.capitalize()}! Access Granted.")
            
            # Execute Decryption
            decrypted_text = EmotionVault.decrypt_message(input_encrypted_text, input_key.encode())
            
            if decrypted_text:
                st.info(f"**🔓 Decrypted Secret:** {decrypted_text}")
            else:
                st.error("Invalid Decryption Key. The math doesn't check out.")
        else:
            st.error(f"❌ Access Denied. The vault requires a '{required_emotion.capitalize()}' state. You look '{detected_emotion.capitalize()}'.")
        
        # Display the cool visualization regardless of success/fail
        st.write("📊 **Biometric Confidence Breakdown:**")
        st.bar_chart(confidence_scores)
        
        # Low confidence warning
        max_confidence = max(confidence_scores.values())
        if max_confidence < 40:
            st.warning("⚠️ Low confidence detected. Please ensure your face is well-lit and clearly visible to the camera.")