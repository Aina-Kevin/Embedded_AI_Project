import cv2
import mediapipe as mp
import urllib.request
import requests
import numpy as np
import math 
import time


def distance(id4_coords, id8_coords):
    if id4_coords and id8_coords:
        x1, y1 = id4_coords
        x2, y2 = id8_coords
        longeur = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        cv2.line(image, id4_coords, id8_coords, (255, 0, 0), 2)
        # longeur = longeur / 100  # Normalisation (si nécessaire)
        print(f"Distance calculée : {longeur:.2f} cm")  # Debug
        return longeur

# Initialisation de Mediapipe Hands
mphands = mp.solutions.hands
hands = mphands.Hands()
mp_draw = mp.solutions.drawing_utils

# URL du flux JPEG de l'ESP32-CAM
# Remplacez par l'URL du flux (par exemple : http://<adresse_IP_de_l_ESP32>/capture)
esp32 = "http://172.20.10.3"
esp32_url = "http://172.20.10.3/capture"
p_time=0
while True:
    try:
        # Télécharger l'image depuis l'ESP32-CAM
        with urllib.request.urlopen(esp32_url) as response:
            # Lire les données JPEG
            image_data = response.read()
        
        # Convertir les données JPEG en tableau numpy
        np_array = np.frombuffer(image_data, np.uint8)
        image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
        image = cv2.flip(image, 1)  # Retourner horizontalement pour effet miroir

        # Conversion de l'image de BGR en RGB pour Mediapipe
        imgRGB = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # Traitement de l'image pour détecter les mains
        result = hands.process(imgRGB)

        # Vérification si des landmarks sont détectés
        if result.multi_hand_landmarks:
            for hand_landmarks in result.multi_hand_landmarks:
                id4_coords = None
                id8_coords = None

                for id, lm in enumerate(hand_landmarks.landmark):
                    h, w, c = image.shape  # Dimensions de l'image
                    cx, cy = int(lm.x * w), int(lm.y * h)

                    # Vérification pour les IDs 4 et 8
                    if id == 4:  # Pouce
                        id4_coords = (cx, cy)
                        cv2.circle(image, (cx, cy), 15, (0, 255, 0), cv2.FILLED)
                    if id == 8:  # Index
                        id8_coords = (cx, cy)
                        cv2.circle(image, (cx, cy), 15, (0, 255, 0), cv2.FILLED)

                # Calcul de la distance si les deux points sont trouvés
                longeur = distance(id4_coords, id8_coords)
                if longeur is not None and longeur > 100:  # Seuil de 2 cm
                    requests.get(f'{esp32}/led/on')
                    print("LED allumée")

                else:
                    requests.get(f'{esp32}/led/off')
                    print("LED éteinte")
                # Dessin des landmarks et des connexions sur l'image
                mp_draw.draw_landmarks(image, hand_landmarks, mphands.HAND_CONNECTIONS)

        # Calcul du FPS
        c_time = time.time()
        fps = 1 / (c_time - p_time) if c_time - p_time != 0 else 0  # Protection contre la division par zéro
        p_time = c_time

        # Affichage du FPS sur l'image
        cv2.putText(image, f'FPS: {int(fps)}', (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Afficher l'image
        cv2.imshow("ESP32-CAM Stream", image)

        # Quitter la boucle si 'q' est pressée
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    except Exception as e:
        print(f"Erreur lors de la récupération de l'image : {e}")
        break

# Libérer les ressources
cv2.destroyAllWindows()
