import cv2
from ultralytics import YOLO
from flask import Flask, Response
from hand_evaluator import best_hand, cards_in_hand_area

model = YOLO('best1.pt')
rtmp_url = "rtmp://rtmp-server:1935/live/balatro"

app = Flask(__name__)

def draw_best_hand(frame, hand):
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.45, min(0.75, frame.shape[1] / 1280))
    lines = ["MEJOR MANO: esperando cartas"] if hand is None else [
        "MEJOR MANO: {} | aprox. {} pts ({} x {})".format(
            hand.name.upper().replace("Ó", "O").replace("Á", "A"),
            hand.score,
            hand.chips,
            hand.mult,
        ),
        "Cartas: {}".format(", ".join(hand.cards)),
    ]
    line_height = int(28 * scale)
    padding = int(12 * scale)
    widths = [cv2.getTextSize(line, font, scale, 1)[0][0] for line in lines]
    box_width = min(frame.shape[1] - 1, max(widths) + padding * 2)
    box_height = line_height * len(lines) + padding * 2
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (box_width, box_height), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.82, frame, 0.18, 0, frame)

    for index, line in enumerate(lines):
        y = padding + (index + 1) * line_height
        cv2.putText(frame, line, (padding, y), font, scale, (255, 255, 255), 1, cv2.LINE_AA)


def generate_frames():
    cap = cv2.VideoCapture(rtmp_url)
    frame_count = 0 
    while True:
        success, frame = cap.read()
        if not success:
            break
        
        # PROCESAR SOLO 1 DE CADA 3 CUADROS para liberar a la CPU
        frame_count += 1
        if frame_count % 3 != 0:
            continue

        # Inferencia
        results = model.predict(frame, conf=0.4, iou=0.45, device=0, verbose=False)
        result = results[0]
        annotated_frame = result.plot()
        hand_detections = []
        if result.boxes is not None:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                label_id = int(box.cls[0])
                hand_detections.append(
                    (result.names[label_id], (x1 + x2) / 2, (y1 + y2) / 2)
                )

        hand_labels = cards_in_hand_area(
            hand_detections, frame.shape[1], frame.shape[0]
        )
        draw_best_hand(annotated_frame, best_hand(hand_labels))
        
        ret, buffer = cv2.imencode('.jpg', annotated_frame)
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000)