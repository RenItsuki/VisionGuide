from ultralytics import YOLO

model = YOLO("yolo26n.pt")
model.train(data="HomeObjects-3K.yaml", epochs=100, imgsz=640)
