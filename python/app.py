import streamlit as st
from cryptography.fernet import Fernet
from deepface import DeepFace
import numpy as np
from PIL import Image
from db_manager import DatabaseManager # basic dummy database

# Initialize the Database Connection
db = DatabaseManager()

@st.cache_resource
def preload_ai_model():
    try:
        DeepFace.analyze(np.zeros((224, 224, 3), dtype=np.uint8), actions=['emotion'], enforce_detection=False)
    except Exception:
        pass
    return True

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
            f = Fernet(key)
            return f.decrypt(encrypted_message.encode()).decode()
        except ValueError:
            return None
        except Exception:
            return None

# --- 2. AI VISION ENGINE ---
def analyze_emotion(image_file):
    try:
        image = Image.open(image_file)
        img_array = np.array(image)
        result = DeepFace.analyze(img_array, actions=['emotion'], enforce_detection=False)
        if isinstance(result, list):
            result = result[0]
        return result['dominant_emotion'], result.get('emotion', {})
    except Exception as e:
        return None, {}

# --- 3. STREAMLIT UI ---
st.set_page_config(page_title="Emotion-Aware Vault", layout="centered")
st.title("🧠 Emotion-Aware Encryption Vault")
st.write("Lock your data. Unlock it with your feelings.")

# --- SIMULATE LOGIN (Required for the Database) ---
users = db.get_all_users()
if users:
    usernames = {user['username']: user['user_id'] for user in users}
    selected_username = st.sidebar.selectbox("Simulate Login As:", list(usernames.keys()))
    current_user_id = usernames[selected_username]
    st.sidebar.success(f"Logged in as ID: {current_user_id}")
else:
    st.sidebar.error("Database connection failed or no users found.")
    st.stop() # Stop the app if DB fails

tab1, tab2 = st.tabs(["🔒 Encrypt Data", "🔓 Decrypt Data"])

with tab1:
    st.subheader("Create a Secure Message")
    filename = st.text_input("Name your file (e.g., secret_plans.txt):")
    secret_text = st.text_area("Enter your secret message:")
    target_emotion = st.selectbox("Select the emotion required to unlock this:", 
                                  ['happy', 'neutral', 'sad', 'angry', 'surprise'])
    
    if st.button("Encrypt & Save to Database"):
        if secret_text and filename:
            key = EmotionVault.generate_key()
            encrypted_text = EmotionVault.encrypt_message(secret_text, key)
            
            # SAVE TO MYSQL DATABASE INSTEAD OF JUST SHOWING IT
            # We need to add an 'encryption_key' column to your table for this!
            conn = db.connect()
            cursor = conn.cursor()
            
            # We are mapping the emotion to the required_role_id for now
            # In a real app, you'd have an 'Emotions' table instead of 'Roles'
            emotion_mapping = {'happy': 1, 'neutral': 2, 'sad': 3, 'angry': 4, 'surprise': 5}
            required_id = emotion_mapping.get(target_emotion, 1)

            try:
                # IMPORTANT: You need to alter your encrypted_files table to hold the key!
                query = "INSERT INTO encrypted_files (filename, ciphertext, required_role_id) VALUES (%s, %s, %s)"
                cursor.execute(query, (filename, encrypted_text, required_id))
                conn.commit()
                st.success("Message Encrypted and Saved to Vault!")
                st.info(f"Your Master Key: {key.decode()} (Keep this safe!)")
            except Exception as e:
                 st.error(f"Database Error: {e}")
            finally:
                cursor.close()
                conn.close()

        else:
            st.error("Please enter a filename and a message.")

with tab2:
    st.subheader("Unlock a Message from the Vault")
    
    # FETCH FILES FROM DATABASE
    conn = db.connect()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT file_id, filename, required_role_id FROM encrypted_files")
    saved_files = cursor.fetchall()
    cursor.close()
    conn.close()

    if saved_files:
        file_options = {f"{f['filename']} (ID: {f['file_id']})": f for f in saved_files}
        selected_file_label = st.selectbox("Select a file to decrypt:", list(file_options.keys()))
        selected_file = file_options[selected_file_label]
        
        # Reverse mapping to get emotion name
        reverse_emotion_mapping = {1: 'happy', 2: 'neutral', 3: 'sad', 4: 'angry', 5: 'surprise'}
        required_emotion = reverse_emotion_mapping.get(selected_file['required_role_id'], 'neutral')
        
        st.write(f"🔒 **Required Emotion to Unlock:** {required_emotion.capitalize()}")
        input_key = st.text_input("Enter the Decryption Key for this file:")

        st.write("📸 **Face Scan Verification**")
        camera_photo = st.camera_input("Snap a photo showing the required emotion to decrypt")
        
        if camera_photo and input_key:
            with st.spinner("Analyzing emotion..."):
                detected_emotion, confidence_scores = analyze_emotion(camera_photo)
            
            if detected_emotion.lower() == required_emotion.lower():
                st.success(f"✅ Emotion Matched: {detected_emotion.capitalize()}! Access Granted.")
                
                # Fetch the ciphertext from the DB
                conn = db.connect()
                cursor = conn.cursor()
                cursor.execute("SELECT ciphertext FROM encrypted_files WHERE file_id = %s", (selected_file['file_id'],))
                ciphertext = cursor.fetchone()[0]
                cursor.close()
                conn.close()

                # Execute Decryption
                decrypted_text = EmotionVault.decrypt_message(ciphertext, input_key.encode())
                
                if decrypted_text:
                    st.info(f"**🔓 Decrypted Secret:** {decrypted_text}")
                else:
                    st.error("Invalid Decryption Key. The math doesn't check out.")
            else:
                st.error(f"❌ Access Denied. The vault requires a '{required_emotion.capitalize()}' state. You look '{detected_emotion.capitalize()}'.")
            
            st.write("📊 **Biometric Confidence Breakdown:**")
            st.bar_chart(confidence_scores)
    else:
        st.info("The vault is empty. Encrypt a message first!")