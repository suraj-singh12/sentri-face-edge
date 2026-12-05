export function photoBoxStyle(box, frame) {
  return {
    left: `${100 * box.x / frame.width}%`, top: `${100 * box.y / frame.height}%`,
    width: `${100 * box.width / frame.width}%`, height: `${100 * box.height / frame.height}%`,
  };
}
