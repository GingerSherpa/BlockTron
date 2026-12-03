const canvas = document.querySelector("#display");
const context = canvas.getContext("2d", { alpha: false });

const elements = {
  blockHeight: document.querySelector("#block-height"),
  brightness: document.querySelector("#brightness"),
  brightnessValue: document.querySelector("#brightness-value"),
  btcControls: document.querySelector("#btc-controls"),
  clock: document.querySelector("#clock"),
  customControls: document.querySelector("#custom-controls"),
  customParams: document.querySelector("#custom-params"),
  error: document.querySelector("#error-banner"),
  exportPng: document.querySelector("#export-png"),
  frameSummary: document.querySelector("#frame-summary"),
  grid: document.querySelector("#led-grid"),
  guides: document.querySelector("#layout-guides"),
  litPixels: document.querySelector("#lit-pixels"),
  liveClock: document.querySelector("#live-clock"),
  logicalSize: document.querySelector("#logical-size"),
  moscowTime: document.querySelector("#moscow-time"),
  pixelInspector: document.querySelector("#pixel-inspector"),
  presetContainer: document.querySelector("#preset-container"),
  presetList: document.querySelector("#preset-list"),
  price: document.querySelector("#price"),
  reset: document.querySelector("#reset-frame"),
  screenSelect: document.querySelector("#screen-select"),
  sourceFile: document.querySelector("#source-file"),
  sourceStatus: document.querySelector("#source-status"),
  statusPixel: document.querySelector("#status-pixel"),
  ticker: document.querySelector("#ticker"),
};

const defaults = {
  blockHeight: "900736",
  moscowTime: "912",
  price: "109600",
  ticker: "BITCOIN NETWORK ONLINE",
};

const state = {
  activeScreen: "btc:dashboard",
  brightness: 10,
  config: null,
  customFrames: {},
  customParams: {},
  frameRequestToken: 0,
  hoverPixel: null,
  lastFrame: null,
  lastRevision: null,
  tickerTimer: null,
  tickerWidth: 0,
  tickerX: 0,
};

function dimColor(color, level) {
  const clamped = Math.max(1, Math.min(Number(level), 10));
  if (clamped === 10) {
    return color;
  }
  const fraction = clamped / 10;
  const channel = (shift) => {
    const scaled = ((color >> shift) & 0xff) * fraction;
    return scaled > 0 ? Math.max(Math.trunc(scaled), 1) : 0;
  };
  return (channel(16) << 16) | (channel(8) << 8) | channel(0);
}

function colorToCss(color) {
  return `#${color.toString(16).padStart(6, "0")}`;
}

function currentClock() {
  const now = new Date();
  return `${String(now.getHours()).padStart(2, "0")}${String(now.getMinutes()).padStart(2, "0")}`;
}

function glyphFor(font, character) {
  return font.glyphs[String(character.codePointAt(0))]
    ?? font.glyphs["0"]
    ?? null;
}

function layoutText(font, text) {
  const glyphs = [];
  let cursorX = 0;
  let top = 0;
  let bottom = 0;
  let right = 0;

  for (const character of text) {
    const glyph = glyphFor(font, character);
    if (!glyph) {
      continue;
    }
    const glyphTop = -glyph.height - glyph.dy;
    glyphs.push({ glyph, x: cursorX + glyph.dx, y: glyphTop });
    top = Math.min(top, glyphTop);
    bottom = Math.max(bottom, -glyph.dy);
    right = Math.max(right, cursorX + glyph.shiftX, cursorX + glyph.dx + glyph.width);
    cursorX += glyph.shiftX;
  }

  return {
    glyphs,
    top,
    width: right,
    height: bottom - top,
  };
}

function setPixel(frame, x, y, color) {
  const { width, height } = state.config.display;
  if (x < 0 || y < 0 || x >= width || y >= height) {
    return;
  }
  frame[y * width + x] = color;
}

function drawText(frame, font, text, x, y, color, scale = 1) {
  const layout = layoutText(font, text);
  for (const item of layout.glyphs) {
    const glyphX = x + item.x * scale;
    const glyphY = y + (item.y - layout.top) * scale;
    for (let row = 0; row < item.glyph.rows.length; row += 1) {
      const pixels = item.glyph.rows[row];
      for (let column = 0; column < pixels.length; column += 1) {
        if (pixels[column] !== "1") {
          continue;
        }
        for (let scaleY = 0; scaleY < scale; scaleY += 1) {
          for (let scaleX = 0; scaleX < scale; scaleX += 1) {
            setPixel(
              frame,
              glyphX + column * scale + scaleX,
              glyphY + row * scale + scaleY,
              color,
            );
          }
        }
      }
    }
  }
  return layout;
}

function drawLayer(frame, layer, text, override = {}) {
  if (!layer) {
    return { width: 0, height: 0 };
  }
  const font = state.config.fonts[layer.font];
  if (!font || !text) {
    return { width: 0, height: 0 };
  }
  const x = override.x ?? layer.position[0];
  const y = override.y ?? Math.max(0, layer.position[1]);
  return drawText(
    frame,
    font,
    text,
    x,
    y,
    dimColor(layer.color, state.brightness),
    layer.scale,
  );
}

function isCustomScreen(screenKey = state.activeScreen) {
  return screenKey.startsWith("screen:");
}

function customScreenId(screenKey = state.activeScreen) {
  return screenKey.slice("screen:".length);
}

function getScreenMeta(screenId) {
  return (state.config?.screens ?? []).find((item) => item.id === screenId) ?? null;
}

function renderPanel(frame, { includeOverlays = true } = {}) {
  const { width, height } = state.config.display;
  const scale = 10;
  const useGrid = elements.grid.checked;
  canvas.width = width * scale;
  canvas.height = height * scale;
  context.fillStyle = "#020303";
  context.fillRect(0, 0, canvas.width, canvas.height);

  let lit = 0;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const color = frame[y * width + x];
      if (color !== 0) {
        lit += 1;
      }
      if (useGrid) {
        context.fillStyle = color === 0 ? "#111515" : colorToCss(color);
        context.beginPath();
        context.arc(
          x * scale + scale / 2,
          y * scale + scale / 2,
          color === 0 ? 2.55 : 3.25,
          0,
          Math.PI * 2,
        );
        context.fill();
        if (color !== 0) {
          context.fillStyle = "rgba(255, 255, 255, 0.22)";
          context.beginPath();
          context.arc(
            x * scale + scale / 2 - 0.85,
            y * scale + scale / 2 - 0.85,
            1.1,
            0,
            Math.PI * 2,
          );
          context.fill();
        }
      } else if (color !== 0) {
        context.fillStyle = colorToCss(color);
        context.fillRect(x * scale, y * scale, scale, scale);
      }
    }
  }

  if (includeOverlays && elements.guides.checked) {
    context.save();
    context.strokeStyle = "rgba(91, 167, 255, 0.32)";
    context.lineWidth = 1;
    // Center crosshairs
    context.beginPath();
    context.moveTo((width / 2) * scale + 0.5, 0);
    context.lineTo((width / 2) * scale + 0.5, height * scale);
    context.moveTo(0, (height / 2) * scale + 0.5);
    context.lineTo(width * scale, (height / 2) * scale + 0.5);
    context.stroke();
    // 2px safe margin box
    context.strokeStyle = "rgba(240, 188, 78, 0.28)";
    context.strokeRect(
      2 * scale + 0.5,
      scale + 0.5,
      (width - 4) * scale - 1,
      (height - 2) * scale - 1,
    );
    context.restore();
  }

  if (includeOverlays && state.hoverPixel) {
    const { x, y } = state.hoverPixel;
    if (x >= 0 && y >= 0 && x < width && y < height) {
      context.save();
      context.strokeStyle = "rgba(255, 255, 255, 0.72)";
      context.lineWidth = 1;
      context.strokeRect(x * scale + 0.5, y * scale + 0.5, scale - 1, scale - 1);
      context.restore();
    }
  }

  return lit;
}

function updateInspector() {
  if (!state.config || !state.lastFrame || !state.hoverPixel) {
    elements.pixelInspector.textContent = "Hover panel for x,y";
    return;
  }
  const { width, height } = state.config.display;
  const { x, y } = state.hoverPixel;
  if (x < 0 || y < 0 || x >= width || y >= height) {
    elements.pixelInspector.textContent = "Hover panel for x,y";
    return;
  }
  const color = state.lastFrame[y * width + x];
  const colorLabel = color === 0 ? "off" : colorToCss(color).toUpperCase();
  elements.pixelInspector.textContent = `(${x}, ${y}) ${colorLabel}`;
}

function renderBtcFrame() {
  const { width, height } = state.config.display;
  const { layers } = state.config.btc;
  const frame = new Array(width * height).fill(0);

  if (elements.statusPixel.checked && layers.status_pixel) {
    drawLayer(frame, layers.status_pixel, ".");
  }

  if (state.activeScreen === "btc:ticker") {
    const text = elements.ticker.value.trim() || " ";
    const layout = drawLayer(frame, layers.ticker, text, { x: state.tickerX });
    state.tickerWidth = layout.width;
  } else {
    drawLayer(frame, layers.price, elements.price.value);
    drawLayer(frame, layers.blockheight, elements.blockHeight.value);
    drawLayer(frame, layers.moscow, elements.moscowTime.value);
    drawLayer(frame, layers.time, elements.clock.value);
  }

  return frame;
}

function renderCustomFrame() {
  const { width, height } = state.config.display;
  const screenId = customScreenId();
  const raw = state.customFrames[screenId];
  const frame = new Array(width * height).fill(0);
  if (!raw || raw.length !== width * height) {
    return frame;
  }
  for (let i = 0; i < raw.length; i += 1) {
    const color = raw[i];
    frame[i] = color === 0 ? 0 : dimColor(color, state.brightness);
  }
  return frame;
}

function render() {
  if (!state.config) {
    return;
  }
  const frame = isCustomScreen() ? renderCustomFrame() : renderBtcFrame();
  state.lastFrame = frame;
  const lit = renderPanel(frame);
  elements.litPixels.textContent = `${lit} LEDs lit`;
  updateInspector();

  if (isCustomScreen()) {
    const meta = getScreenMeta(customScreenId());
    const title = meta?.title ?? customScreenId();
    elements.frameSummary.textContent =
      meta?.description || `${title} · brightness ${state.brightness}/10`;
    elements.sourceFile.textContent = meta?.source ?? "emulator/screens/";
    canvas.setAttribute("aria-label", `BlockTron preview of ${title}`);
  } else {
    const modeLabel = state.activeScreen === "btc:ticker" ? "Ticker" : "Dashboard";
    elements.frameSummary.textContent = `${modeLabel} · brightness ${state.brightness}/10`;
    elements.sourceFile.textContent = state.config.source.path;
    canvas.setAttribute(
      "aria-label",
      state.activeScreen === "btc:ticker"
        ? `BlockTron ticker showing ${elements.ticker.value}`
        : `BlockTron display showing bitcoin price ${elements.price.value}, block ${elements.blockHeight.value}, Moscow time ${elements.moscowTime.value}, and time ${elements.clock.value}`,
    );
  }
}

function setStatus(stateName, message) {
  elements.sourceStatus.dataset.state = stateName;
  elements.sourceStatus.querySelector("strong").textContent = message;
}

function showError(message) {
  elements.error.textContent = message;
  elements.error.hidden = false;
  setStatus("error", "Source error");
}

function clearError() {
  elements.error.hidden = true;
  elements.error.textContent = "";
}

function updateTickerTimer({ reset = false } = {}) {
  if (state.tickerTimer) {
    clearInterval(state.tickerTimer);
    state.tickerTimer = null;
  }
  if (reset) {
    state.tickerX = 0;
  }
  if (state.activeScreen !== "btc:ticker" || !state.config) {
    return;
  }

  state.tickerTimer = setInterval(() => {
    state.tickerX -= 1;
    if (state.tickerX < -state.tickerWidth) {
      state.tickerX = state.config.display.width;
    }
    render();
  }, 90);
}

function ensureScreenParams(meta) {
  if (!meta) {
    return {};
  }
  const existing = state.customParams[meta.id] ?? {};
  const next = {};
  for (const param of meta.params ?? []) {
    next[param.name] = Object.prototype.hasOwnProperty.call(existing, param.name)
      ? existing[param.name]
      : param.default;
  }
  state.customParams[meta.id] = next;
  return next;
}

async function fetchCustomFrame(screenId) {
  const meta = getScreenMeta(screenId);
  if (!meta) {
    return;
  }
  if (meta.error) {
    showError(meta.error);
    return;
  }
  const params = ensureScreenParams(meta);
  const token = ++state.frameRequestToken;
  try {
    const response = await fetch("/api/frame", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ screen: screenId, params }),
      cache: "no-store",
    });
    const payload = await response.json();
    if (token !== state.frameRequestToken) {
      return;
    }
    if (!response.ok) {
      showError(payload.error ?? `Screen render failed: ${response.status}`);
      return;
    }
    state.customFrames[screenId] = payload.pixels;
    clearError();
    setStatus("ready", "Source synced");
    render();
  } catch (error) {
    if (token === state.frameRequestToken) {
      showError(error.message);
    }
  }
}

function renderCustomControls(meta) {
  elements.customParams.innerHTML = "";
  elements.presetList.innerHTML = "";

  if (!meta) {
    elements.presetContainer.hidden = true;
    return;
  }

  const params = ensureScreenParams(meta);
  const presetEntries = Object.entries(meta.presets ?? {});
  elements.presetContainer.hidden = presetEntries.length === 0;
  for (const [name, presetValues] of presetEntries) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "preset-btn";
    button.textContent = name;
    button.addEventListener("click", () => {
      state.customParams[meta.id] = { ...params, ...presetValues };
      renderCustomControls(meta);
      fetchCustomFrame(meta.id);
    });
    elements.presetList.append(button);
  }

  for (const param of meta.params ?? []) {
    const fieldId = `param-${meta.id}-${param.name}`;
    const value = params[param.name];

    if (param.type === "boolean") {
      const label = document.createElement("label");
      label.className = "toggle field";
      const input = document.createElement("input");
      input.id = fieldId;
      input.type = "checkbox";
      input.checked = Boolean(value);
      const track = document.createElement("span");
      track.setAttribute("aria-hidden", "true");
      input.addEventListener("change", () => {
        state.customParams[meta.id][param.name] = input.checked;
        fetchCustomFrame(meta.id);
      });
      label.append(input, track, document.createTextNode(param.label));
      elements.customParams.append(label);
      continue;
    }

    const wrapper = document.createElement("div");
    wrapper.className = "field";
    const label = document.createElement("label");
    label.htmlFor = fieldId;
    label.textContent = param.label;
    wrapper.append(label);

    if (param.type === "select") {
      const select = document.createElement("select");
      select.id = fieldId;
      for (const optionValue of param.options ?? []) {
        const option = document.createElement("option");
        option.value = String(optionValue);
        option.textContent = String(optionValue);
        option.selected = String(optionValue) === String(value);
        select.append(option);
      }
      select.addEventListener("change", () => {
        state.customParams[meta.id][param.name] = select.value;
        fetchCustomFrame(meta.id);
      });
      wrapper.append(select);
    } else if (param.type === "number") {
      const input = document.createElement("input");
      input.id = fieldId;
      input.type = "number";
      input.value = String(value ?? 0);
      if (param.min !== undefined) input.min = String(param.min);
      if (param.max !== undefined) input.max = String(param.max);
      if (param.step !== undefined) input.step = String(param.step);
      input.addEventListener("input", () => {
        const parsed = Number(input.value);
        if (!Number.isNaN(parsed)) {
          state.customParams[meta.id][param.name] = parsed;
          fetchCustomFrame(meta.id);
        }
      });
      wrapper.append(input);
    } else {
      const input = document.createElement("input");
      input.id = fieldId;
      input.type = "text";
      input.value = String(value ?? "");
      input.spellcheck = false;
      if (param.maxLength !== undefined) {
        input.maxLength = Number(param.maxLength);
      }
      input.addEventListener("input", () => {
        state.customParams[meta.id][param.name] = input.value;
        fetchCustomFrame(meta.id);
      });
      wrapper.append(input);
    }

    elements.customParams.append(wrapper);
  }
}

function populateScreenSelector() {
  const select = elements.screenSelect;
  const previous = state.activeScreen;
  select.innerHTML = "";

  const btcGroup = document.createElement("optgroup");
  btcGroup.label = "Built-in BTC";
  const dashOption = document.createElement("option");
  dashOption.value = "btc:dashboard";
  dashOption.textContent = state.config.btc.available
    ? "BTC Dashboard"
    : "BTC Dashboard (partial layers)";
  const tickerOption = document.createElement("option");
  tickerOption.value = "btc:ticker";
  tickerOption.textContent = "BTC Ticker";
  btcGroup.append(dashOption, tickerOption);
  select.append(btcGroup);

  const screens = state.config.screens ?? [];
  if (screens.length > 0) {
    const customGroup = document.createElement("optgroup");
    customGroup.label = "Concept Screens";
    for (const screen of screens) {
      const option = document.createElement("option");
      option.value = `screen:${screen.id}`;
      option.textContent = screen.error ? `${screen.title} (error)` : screen.title;
      customGroup.append(option);
    }
    select.append(customGroup);
  }

  const validValues = new Set(Array.from(select.options, (opt) => opt.value));
  if (validValues.has(previous)) {
    state.activeScreen = previous;
  } else if (!state.config.btc.available && screens.length > 0) {
    state.activeScreen = `screen:${screens[0].id}`;
  } else {
    state.activeScreen = "btc:dashboard";
  }
  select.value = state.activeScreen;
}

function setActiveScreen(screenKey) {
  state.activeScreen = screenKey;
  elements.screenSelect.value = screenKey;
  const custom = isCustomScreen(screenKey);
  elements.btcControls.hidden = custom;
  elements.customControls.hidden = !custom;
  updateTickerTimer({ reset: screenKey === "btc:ticker" });

  if (custom) {
    const meta = getScreenMeta(customScreenId(screenKey));
    renderCustomControls(meta);
    fetchCustomFrame(customScreenId(screenKey));
  } else {
    clearError();
    render();
  }
}

function resetFrame() {
  elements.grid.checked = true;
  elements.guides.checked = false;
  state.brightness = state.config.brightness;
  elements.brightness.value = String(state.brightness);
  elements.brightnessValue.value = String(state.brightness);

  if (isCustomScreen()) {
    const id = customScreenId();
    delete state.customParams[id];
    const meta = getScreenMeta(id);
    renderCustomControls(meta);
    fetchCustomFrame(id);
    return;
  }

  elements.price.value = defaults.price;
  elements.blockHeight.value = defaults.blockHeight;
  elements.moscowTime.value = defaults.moscowTime;
  elements.ticker.value = defaults.ticker;
  elements.liveClock.checked = true;
  elements.clock.disabled = true;
  elements.clock.value = currentClock();
  elements.statusPixel.checked = false;
  setActiveScreen("btc:dashboard");
}

function exportPng() {
  if (!state.config || !state.lastFrame) {
    return;
  }
  renderPanel(state.lastFrame, { includeOverlays: false });
  canvas.toBlob((blob) => {
    renderPanel(state.lastFrame, { includeOverlays: true });
    if (!blob) {
      return;
    }
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const slug = state.activeScreen.replace(/[^a-z0-9]+/gi, "-").toLowerCase();
    link.href = url;
    link.download = `blocktron-${slug}.png`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, "image/png");
}

async function fetchConfig({ initial = false } = {}) {
  const response = await fetch("/api/config", { cache: "no-store" });
  const payload = await response.json();
  if (!response.ok) {
    state.lastRevision = payload.revision;
    throw new Error(payload.error ?? `Config request failed: ${response.status}`);
  }

  state.config = payload;
  state.lastRevision = payload.revision;

  if (initial) {
    state.brightness = payload.brightness;
    elements.brightness.value = String(state.brightness);
    elements.brightnessValue.value = String(state.brightness);
    elements.clock.value = currentClock();
  }

  elements.logicalSize.textContent =
    `${payload.display.width} × ${payload.display.height} px`;
  populateScreenSelector();
  clearError();
  setStatus("ready", initial ? "Source synced" : "Source updated");
  setActiveScreen(state.activeScreen);
}

async function pollRevision() {
  try {
    const response = await fetch("/api/revision", { cache: "no-store" });
    if (!response.ok) {
      return;
    }
    const payload = await response.json();
    if (payload.revision !== state.lastRevision) {
      setStatus("loading", "Reloading source");
      await fetchConfig();
    }
  } catch (error) {
    showError(error.message);
  }
}

elements.screenSelect.addEventListener("change", () => {
  setActiveScreen(elements.screenSelect.value);
});
for (const element of [
  elements.price,
  elements.blockHeight,
  elements.moscowTime,
  elements.clock,
]) {
  element.addEventListener("input", render);
}
elements.ticker.addEventListener("input", () => {
  state.tickerX = 0;
  render();
});
elements.liveClock.addEventListener("change", () => {
  elements.clock.disabled = elements.liveClock.checked;
  if (elements.liveClock.checked) {
    elements.clock.value = currentClock();
  }
  render();
});
elements.brightness.addEventListener("input", () => {
  state.brightness = Number(elements.brightness.value);
  elements.brightnessValue.value = String(state.brightness);
  render();
});
elements.grid.addEventListener("change", render);
elements.guides.addEventListener("change", render);
elements.statusPixel.addEventListener("change", render);
elements.reset.addEventListener("click", resetFrame);
elements.exportPng.addEventListener("click", exportPng);

canvas.addEventListener("mousemove", (event) => {
  if (!state.config) {
    return;
  }
  const rect = canvas.getBoundingClientRect();
  const x = Math.floor(((event.clientX - rect.left) / rect.width) * state.config.display.width);
  const y = Math.floor(((event.clientY - rect.top) / rect.height) * state.config.display.height);
  if (!state.hoverPixel || state.hoverPixel.x !== x || state.hoverPixel.y !== y) {
    state.hoverPixel = { x, y };
    render();
  }
});

canvas.addEventListener("mouseleave", () => {
  if (state.hoverPixel) {
    state.hoverPixel = null;
    render();
  }
});

setInterval(() => {
  if (elements.liveClock.checked) {
    const nextClock = currentClock();
    if (nextClock !== elements.clock.value) {
      elements.clock.value = nextClock;
      if (!isCustomScreen()) {
        render();
      }
    }
  }
}, 1000);
setInterval(pollRevision, 1000);

elements.clock.disabled = true;
fetchConfig({ initial: true }).catch((error) => showError(error.message));
