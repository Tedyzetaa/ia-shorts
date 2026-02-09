import cv2
import mediapipe as mp
import numpy as np

class VirtualCamera:
    def __init__(self):
        self.mp_face_detection = mp.solutions.face_detection
        self.face_detection = self.mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5)

    def generate_crop_coordinates(self, video_path, start_time, end_time, width=9, height=16):
        """
        Gera as coordenadas de corte (X) frame a frame para manter o rosto centralizado.
        Retorna uma lista de coordenadas X para cada frame do segmento.
        """
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        video_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        video_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Calcula o tamanho do crop vertical (9:16)
        target_aspect_ratio = width / height
        crop_width = int(video_height * target_aspect_ratio)
        
        # Garante que não é mais largo que o vídeo original
        if crop_width > video_width:
            crop_width = video_width

        start_frame = int(start_time * fps)
        end_frame = int(end_time * fps)
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        
        crop_coordinates = []
        center_x_smooth = video_width // 2 # Começa no centro

        print(f"--- [Vision] Rastreando rosto de {start_time}s a {end_time}s ({end_frame - start_frame} frames)...")

        for _ in range(start_frame, end_frame):
            ret, frame = cap.read()
            if not ret:
                break

            # Converte para RGB para o MediaPipe
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_detection.process(frame_rgb)

            if results.detections:
                # Pega o primeiro rosto detectado
                detection = results.detections[0]
                bboxC = detection.location_data.relative_bounding_box
                
                # Centro do rosto
                center_x = int((bboxC.xmin + bboxC.width / 2) * video_width)
                
                # Suavização simples (Média Móvel) para a câmera não tremer
                center_x_smooth = int(0.9 * center_x_smooth + 0.1 * center_x)
            
            # Calcula o X inicial do crop (topo esquerdo)
            x1 = center_x_smooth - (crop_width // 2)
            
            # Garante que não sai das bordas
            if x1 < 0: x1 = 0
            if x1 + crop_width > video_width: x1 = video_width - crop_width
            
            crop_coordinates.append(x1)

        cap.release()
        return {
            "crop_coords": crop_coordinates, 
            "crop_width": crop_width, 
            "video_height": video_height,
            "fps": fps
        }