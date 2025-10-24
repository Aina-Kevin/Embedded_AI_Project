#include "esp_camera.h"
#include <WebServer.h>
#include <WiFi.h>

// ===================
// Sélection du modèle de caméra
// ===================
#define CAMERA_MODEL_AI_THINKER // Pour les cartes AI Thinker
#include "camera_pins.h"

// ===========================
// Configuration WiFi
// ===========================
#define LED_PIN 4
const char *ssid = "Aina Kevin";
const char *password = "randriamaholison";

WebServer Server(80); // Initialiser le serveur sur le port 80

void setup() {
  Serial.begin(115200);
  Serial.println();

  // Initialisation de la caméra
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.frame_size = FRAMESIZE_UXGA;
  config.pixel_format = PIXFORMAT_JPEG;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 2;

  if (psramFound()) {
    config.grab_mode = CAMERA_GRAB_LATEST;
  } else {
    config.frame_size = FRAMESIZE_SVGA;
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.fb_count = 1;
  }

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Erreur d'initialisation de la caméra: 0x%x\n", err);
    return;
  }

  // Configuration du capteur
  sensor_t *s = esp_camera_sensor_get();
  if (s && s->id.PID == OV3660_PID) {
    s->set_vflip(s, 1);
    s->set_brightness(s, 1);
    s->set_saturation(s, -2);
  }

  // Connexion au WiFi
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connecté!");
  Serial.print("Adresse IP : ");
  Serial.println(WiFi.localIP());

  // Configuration de la LED
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  // Définir les routes
  Server.on("/capture", []() {
    camera_fb_t *fb = esp_camera_fb_get(); // Capture une image
    if (!fb) {
      Server.send(500, "text/plain", "Erreur : impossible de capturer une image.");
      return;
    }

    // Envoi des en-têtes HTTP
    Server.sendHeader("Content-Type", "image/jpeg");
    Server.sendHeader("Content-Length", String(fb->len));
    Server.send(200);

    // Envoi des données d'image
    WiFiClient client = Server.client();
    client.write((const char *)fb->buf, fb->len);

    // Libération des ressources
    esp_camera_fb_return(fb);
  });

  Server.on("/led/on",HTTP_GET, []() {
      digitalWrite(LED_PIN ,HIGH);
      Serial.println("LED allumée via HTTP");
      Server.send(200, "text/plain", "LED allumée");
  });
  
  Server.on("/led/off",HTTP_GET, []() {
      digitalWrite(LED_PIN, LOW);
      Serial.println("LED éteinte via HTTP");
      Server.send(200, "text/plain", "LED éteinte");
  });

  // Démarrage du serveur
  Server.begin();
  Serial.println("Serveur prêt.");
}

void loop() {
  Server.handleClient();
}

