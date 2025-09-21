import cv2, threading, time
import config

class CameraOpenError(RuntimeError):
    pass

class LowLatencyUSBCapture:
    def __init__(self, index=0, width=1280, height=720, fps=30, backend="auto"):
        if backend.lower() == "dshow":
            cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            raise CameraOpenError(f"Không mở được USB camera index={index}")

        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_FPS,          fps)
        cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)

        self.cap = cap
        self._lock = threading.Lock()
        self._latest = None
        self._alive = True
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()

    def _loop(self):
        while self._alive:
            if not self.cap.grab():
                time.sleep(0.01); continue
            ok, frame = self.cap.retrieve()
            if ok:
                with self._lock:
                    self._latest = frame

    def read(self):
        with self._lock:
            if self._latest is None:
                return False, None
            return True, self._latest.copy()

    def release(self):
        self._alive = False
        try: self._t.join(timeout=0.5)
        except: pass
        self.cap.release()

class CameraReader:
    def __init__(self, src=None):
        if config.USE_USB_CAMERA:
            self.mode = "usb"
            self.usb = LowLatencyUSBCapture(
                index=config.CAMERA_INDEX,
                width=config.USB_WIDTH,
                height=config.USB_HEIGHT,
                fps=config.USB_FPS,
                backend=config.USB_BACKEND,
            )
        else:
            self.mode = "rtsp"
            cap = cv2.VideoCapture(src)
            if not cap.isOpened():
                raise CameraOpenError(f"Không mở được nguồn RTSP: {src}")
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.rtsp = cap

    def read(self):
        if self.mode == "usb":
            return self.usb.read()
        ok = self.rtsp.grab()
        if not ok: return False, None
        return self.rtsp.retrieve()

    def release(self):
        if self.mode == "usb":
            self.usb.release()
        else:
            self.rtsp.release()
