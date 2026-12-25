"""Small sanitized UI previews for the job summary evidence channel, no profile/log upload."""
import base64
import hashlib
import sys
from pathlib import Path
import cv2

root = Path(sys.argv[1])
for name in ['login', 'workspace', 'people', 'review', 'locked', 'native', 'startup', 'warning', 'reopened']:
    path = root / (name + '.png')
    if not path.is_file():
        continue
    image = cv2.imread(str(path))
    h, w = image.shape[:2]
    if image.std() < 4:
        continue
    width = min(1000, w)
    image = cv2.resize(image, (width, round(width*h/w)), interpolation=cv2.INTER_AREA)
    ok, encoded = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 79])
    assert ok
    data = base64.b64encode(encoded).decode('ascii')
    print('W0IMAGE', name, len(data), hashlib.sha256(encoded).hexdigest())
    for offset in range(0, len(data), 3200):
        print('W0JPEG', name, offset, data[offset:offset+3200])
