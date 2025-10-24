import time
import speech_recognition as sr
import cv2
import mediapipe as mp
import urllib.request
import requests
import numpy as np
import math 
import time

# Reconnaissance vocale
def speech_to_text():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source,duration=0.5)
        print("Parlez maintenant...")
        try:
            audio = recognizer.listen(source,timeout=1.5 , phrase_time_limit=1.5)
            text = recognizer.recognize_google(audio, language="fr-FR")
            print(f"Vous avez dit : {text}")
            return text.lower()
        except sr.UnknownValueError:
            print("Je n'ai pas compris ce que vous avez dit.")
            return None
        except sr.RequestError as e:
            print(f"Erreur API : {e}")
            return None

# Calcul de la distance entre deux points
def distance(image, id4_coords, id8_coords):
    if id4_coords and id8_coords:
        x1, y1 = id4_coords
        x2, y2 = id8_coords
        longeur = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        cv2.line(image, id4_coords, id8_coords, (255, 0, 0), 2)
        print(f"Distance calculée : {longeur:.2f} pixels")
        return longeur
    return None

# Initialisation Mediapipe Hands
mphands = mp.solutions.hands
hands = mphands.Hands()
mp_draw = mp.solutions.drawing_utils

# URL du flux de l'ESP32-CAM
esp32 = "http://172.20.10.3"
esp32_url = f"{esp32}/capture"

p_time = 0

while True:
    try:
        # Récupération de l'image depuis l'ESP32-CAM
        with urllib.request.urlopen(esp32_url) as response:
            image_data = response.read()
        np_array = np.frombuffer(image_data, np.uint8)
        image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
        image = cv2.flip(image, 1)

        # Traitement avec Mediapipe
        imgRGB = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        result = hands.process(imgRGB)

        if result.multi_hand_landmarks:
            for hand_landmarks in result.multi_hand_landmarks:
                id4_coords = None
                id8_coords = None

                for id, lm in enumerate(hand_landmarks.landmark):
                    h, w, c = image.shape
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    if id == 4:
                        id4_coords = (cx, cy)
                        cv2.circle(image, (cx, cy), 15, (0, 255, 0), cv2.FILLED)
                    if id == 8:
                        id8_coords = (cx, cy)
                        cv2.circle(image, (cx, cy), 15, (0, 255, 0), cv2.FILLED)

                longeur = distance(image, id4_coords, id8_coords)
                if longeur and longeur > 100:
                    requests.get(f'{esp32}/led/on')
                    print("LED allumée")
                else:
                    requests.get(f'{esp32}/led/off')
                    print("LED éteinte")

                mp_draw.draw_landmarks(image, hand_landmarks, mphands.HAND_CONNECTIONS)

        # Affichage FPS
        c_time = time.time()
        fps = 1 / (c_time - p_time) if c_time - p_time != 0 else 0
        p_time = c_time
        cv2.putText(image, f'FPS: {int(fps)}', (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Commande vocale
        text = speech_to_text()
        if text in ["allumer", "mandeha", "go"]:
            requests.get(f'{esp32}/led/on',timeout=0.5)
        elif text in ["stop", "éteindre", "mijanona"]:
            requests.get(f'{esp32}/led/off',timeout=0.5)

        # cv2.imshow("ESP32-CAM Stream", image)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    except Exception as e:
        print(f"Erreur : {e}")
        break

cv2.destroyAllWindows()
