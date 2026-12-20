# OptiCrypt · Emotion-Aware Encryption

A local Streamlit vault for short messages. Save a message with a random Fernet key, then present the key and hold a chosen facial expression for a one-second camera scan. Use **Scan studio** to try the scanner without creating a message.

## Run locally

Use Python 3.12 and a webcam. From the repository root on Linux or macOS run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r python/requirements.txt
python -m streamlit run python/app.py --server.address 127.0.0.1
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` for the first two commands. Open [localhost:8501](http://localhost:8501) and allow camera access when prompted.

The first scan downloads about 5 MB of model weights from OpenCV Zoo or its Hugging Face mirror. The app checks both SHA-256 hashes before use. To prepare for offline use, run `python python/models.py` once while online. The default cache is `~/.opticrypt/models`. Set `VAULT_MODEL_DIR` to change it. No OpenAI key, GPU or MySQL server is required.

## Using the vault

1. Choose **Scan studio**, select an expression, then **Start camera**. Face a light source and center your face. Press **Scan expression** and hold the pose for one second.
2. In **New record**, choose a name and a message and set the requested expression. **Copy the key before doing anything else.** Every message has its own key and the app has no key recovery.
3. In **My vault**, search by name or ID, or filter by expression. Choose **Unlock** on the desired row. Enter its key and continue to the camera. Use **Lock now** to clear the message. It also hides after 60 seconds or when the tab becomes hidden. Copied content remains on your clipboard.

If a camera is unavailable, check browser permissions and close any other camera apps. Use localhost or HTTPS. For a repeated mismatch, use Scan studio to check the scores in better lighting. Choose an expression you can reproduce before saving important data.

## What the scanner checks

[YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) must find one clear, sufficiently large face in each of five different frames. The scanner checks head angle, exposure and blur and aligns the face using five landmarks. [Progressive Teacher with MobileFaceNet](https://github.com/opencv/opencv_zoo/tree/main/models/facial_expression_recognition) scores seven expression classes on the aligned crop. The original five unlock choices and their numeric IDs remain compatible.

At least four frames must agree at a score of 0.60 or higher. The winning mean must reach 0.60 and lead the next class by 0.20. These are application thresholds. Scores are not calibrated probabilities. Performance depends on the person, camera, pose and lighting. The scan describes visible expressions and cannot determine inner feelings, verify identity or establish liveness. A photo or replay could fool it.

## Storage and privacy

- Run on a trusted single-user machine. This app has no account isolation. Anyone who can reach the server can list message names and requested expressions. The old simulated user selector did not enforce ownership.
- The browser sends five JPEGs to the Streamlit process when you scan. Run it on localhost to keep them on your device. The app stops capture after each burst and does not write frames, keys or plaintext to the database. The UI sends the key only with an unlock attempt. It clears its in-memory key on success or navigation away from the scan.
- SQLite creates `~/.opticrypt/vault.sqlite3` automatically. Override the path with `VAULT_DB`. Message names and required expression IDs are visible in storage. Message contents use [Fernet](https://cryptography.io/en/latest/fernet/). Keep the key separate from the database. Anyone with both can read the message independently of the app's expression check.
- For an existing MySQL installation, rotate any previously exposed credentials and install `mysql-connector-python`. Set `VAULT_BACKEND=mysql`, `MYSQL_USER`, `MYSQL_PASSWORD` and optionally `MYSQL_HOST` and `MYSQL_DATABASE` (defaults are localhost and opticrypt_db). Use a restricted account with SELECT and INSERT on the original encrypted_files table. It needs an auto-increment file_id, filename, ciphertext and required_role_id. The app neither migrates nor deletes existing rows. SQLite and MySQL are separate stores.

## Frontend development

The React and Framer Motion interface is packaged in `python/frontend` so the local app needs no CDN or Node server. Streamlit sends record metadata into the component and handles encryption and model inference in Python. The UI never supplies a trusted expression result.

Use Node 22 to edit the source in `ui`. Run the following from the repository root and reload the Streamlit page after rebuilding.

```sh
cd ui
npm install
npm run build
```

## Tests

```sh
PYTHONPATH=python VAULT_TEST_MODELS=1 python -m unittest discover -s tests -v
node --test tests/camera.test.cjs
```

The integration test uses a public NASA portrait from scikit-image and the two verified model files. It exercises a match, a wrong target, an empty frame and two faces. Omit VAULT_TEST_MODELS for offline unit tests. The Streamlit test simulates a camera result. The Node tests use mock media devices.

[Original project video](https://www.loom.com/share/ef0971a2dcf24edf8b888bb7b00847ec) by Harry.
