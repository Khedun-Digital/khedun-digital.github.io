const vertexSource = `
attribute vec2 position;
varying vec2 uv;
void main() {
  uv = position * 0.5 + 0.5;
  gl_Position = vec4(position, 0.0, 1.0);
}`;

const fragmentSource = `
precision mediump float;
varying vec2 uv;
uniform sampler2D colour;
uniform vec2 cursor;
uniform float strength;
uniform float aspect;
void main() {
  vec2 offset = (uv - cursor) * vec2(aspect, 1.0);
  float distanceToCursor = length(offset);
  float edge = 0.013 * sin(31.0 * uv.x + 8.0 * uv.y) * sin(20.0 * uv.y);
  float reveal = 1.0 - smoothstep(0.075, 0.285, distanceToCursor + edge);
  vec4 portrait = texture2D(colour, uv);
  gl_FragColor = vec4(portrait.rgb, portrait.a * reveal * strength);
}`;

function compile(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    gl.deleteShader(shader);
    return null;
  }
  return shader;
}

export async function setupPortrait(panel, stillAllowed, initialPoint) {
  const canvas = panel.querySelector("canvas");
  const image = panel.querySelector(".profile.colour");
  try {
    await image.decode();
  } catch {
    return;
  }
  if (!stillAllowed()) return;

  const gl = canvas.getContext("webgl", { alpha: true, antialias: false, premultipliedAlpha: false });
  if (!gl) return;
  const vertex = compile(gl, gl.VERTEX_SHADER, vertexSource);
  const fragment = compile(gl, gl.FRAGMENT_SHADER, fragmentSource);
  if (!vertex || !fragment) return;

  const program = gl.createProgram();
  gl.attachShader(program, vertex);
  gl.attachShader(program, fragment);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
  gl.deleteShader(vertex);
  gl.deleteShader(fragment);
  gl.useProgram(program);

  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const position = gl.getAttribLocation(program, "position");
  gl.enableVertexAttribArray(position);
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);

  const texture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);

  const cursor = gl.getUniformLocation(program, "cursor");
  const strength = gl.getUniformLocation(program, "strength");
  const aspect = gl.getUniformLocation(program, "aspect");
  let target = [0.5, 0.5];
  let point = target;
  let targetStrength = 0;
  let opacity = 0;
  let frame = 0;
  let lost = false;

  function render() {
    frame = 0;
    if (lost || !stillAllowed()) {
      canvas.hidden = true;
      return;
    }
    point = point.map((value, index) => value + (target[index] - value) * 0.27);
    opacity += (targetStrength - opacity) * 0.23;
    if (targetStrength === 0 && opacity < 0.012) {
      canvas.hidden = true;
      return;
    }
    canvas.hidden = false;
    const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
    const width = Math.max(1, Math.round(canvas.clientWidth * ratio));
    const height = Math.max(1, Math.round(canvas.clientHeight * ratio));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
      gl.viewport(0, 0, width, height);
    }
    gl.uniform2fv(cursor, point);
    gl.uniform1f(strength, opacity);
    gl.uniform1f(aspect, width / height);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (Math.abs(targetStrength - opacity) > 0.012 || Math.hypot(target[0] - point[0], target[1] - point[1]) > 0.003) {
      frame = requestAnimationFrame(render);
    }
  }

  function positionReveal(event) {
    if (event.pointerType !== "mouse" || lost || !stillAllowed()) return;
    const rect = image.getBoundingClientRect();
    target = [(event.clientX - rect.left) / rect.width, 1 - (event.clientY - rect.top) / rect.height];
    if (canvas.hidden) point = target;
    targetStrength = 1;
    if (!frame) frame = requestAnimationFrame(render);
  }

  panel.addEventListener("pointermove", positionReveal, { passive: true });
  panel.addEventListener("pointerleave", () => {
    targetStrength = 0;
    if (!frame && !canvas.hidden) frame = requestAnimationFrame(render);
  });
  panel.addEventListener("portraitpause", () => {
    cancelAnimationFrame(frame);
    frame = 0;
    targetStrength = opacity = 0;
    canvas.hidden = true;
  });
  canvas.addEventListener("webglcontextlost", () => {
    lost = true;
    canvas.hidden = true;
    panel.dataset.engine = "css";
  });
  if (panel.matches(":hover")) positionReveal(initialPoint());
  return true;
}
