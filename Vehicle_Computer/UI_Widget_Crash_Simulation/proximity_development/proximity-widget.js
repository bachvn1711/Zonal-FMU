const canvas = document.getElementById('canvas');
const ctx = canvas.getContext('2d');

// Threshold sliders
const closeSlider = document.getElementById('closeSlider');
const crashSlider = document.getElementById('crashSlider');
const closeValue = document.getElementById('closeValue');
const crashValue = document.getElementById('crashValue');

// Proximity bar
const proximityFill = document.getElementById('proximityFill');

// Sounds
const closeSound = new Audio('close.mp3');
const crashSound = new Audio('crash.mp3');

let playedClose = false;
let playedCrash = false;
let flash = false;
let carImage = new Image();
carImage.src = 'C:/Users/NOD9HC/Downloads/DonNguyen/basis_commands/python/automative/hit_and_run/Sub_System/Vehicle_Computer/UI_Widget_Crash_Simulation/dataset/car_topdown_view_v2.png'; // use your provided path!

const movableImage = new Image();
movableImage.src = 'C:/Users/NOD9HC/Downloads/DonNguyen/basis_commands/python/automative/hit_and_run/Sub_System/Vehicle_Computer/UI_Widget_Crash_Simulation/dataset/moveable/car_hitting_v1.webp'; // use your provided path!

// Create a detector instance
let crash_status = 0;
let warning_status = 2; // Default NA
const detector = new CrashCollisionDetector(handleCrashBitPulse, handleRadarInRange);
const RadarSensorInRange_API = "Vehicle.Exterior.Radar.Front.IsObjectInRange"; // datatype: uint8
const InjectionCrashType_API = "Vehicle.CrashOutput.InjectionCrashType"; //datatype: uint8

// For sending data to DataBroker
function onWidgetLoaded(options) {
    setApiValue(RadarSensorInRange_API, parseInt(2))
    setApiValue(InjectionCrashType_API, parseInt(0))
}

// ================= Cycly task to transmit the speed to KUKSA ================================================
setInterval(() => {
  // Push crash status if changed
  if (crash_status !== detector.last_sent_crash_status) {
    console.log('[GET FROM KUKSA] CrashStatus before updating:', getApiValue(InjectionCrashType_API));
    setApiValue(InjectionCrashType_API, crash_status);
    detector.last_sent_crash_status = crash_status;
    console.log('[SEND TO KUKSA] CrashStatus updated:', crash_status);
  }

  // Push radar warning if changed
  if (warning_status !== detector.last_sent_warning_status) {
    console.log('[GET FROM KUKSA] RadarStatus before updating:', getApiValue(RadarSensorInRange_API));
    setApiValue(RadarSensorInRange_API, warning_status);
    detector.last_sent_warning_status = warning_status;
    console.log('[SEND TO KUKSA] RadarStatus updated:', warning_status);
  }

}, 200);

function drawCarImage(x, y, width, height) {
  // Draw car image
  if (carImage.complete) {
    ctx.drawImage(carImage, x, y, width, height);
  } else {
    carImage.onload = () => ctx.drawImage(carImage, x, y, width, height);
  }
}

function hideMovableOverlay() {
  const overlay = document.getElementById('movable-img-overlay');
  if (overlay) overlay.style.display = 'none';
}

function drawMovableObjectImage(rect) {
  const ext = movableImage.src.split('.').pop().toLowerCase();
  const isAnimated = ['gif', 'webp'].includes(ext);

  if (!movableImage.complete) {
    movableImage.onload = () => drawMovableObjectImage(rect);
    return;
  }

  ctx.save();

  // If it's not animated, draw directly on canvas
  if (!isAnimated) {
    ctx.drawImage(movableImage, rect.x, rect.y, rect.width, rect.height);
  } else {
    // Add or reuse animated <img> overlay
    let overlay = document.getElementById('movable-img-overlay');
    if (!overlay) {
      overlay = document.createElement('img');
      overlay.id = 'movable-img-overlay';
      overlay.style.position = 'absolute';
      overlay.style.pointerEvents = 'none';
      overlay.style.zIndex = 10;
      overlay.src = movableImage.src;
      document.body.appendChild(overlay);
    }

    // Position overlay over canvas
    const canvasRect = canvas.getBoundingClientRect();
    overlay.style.left = `${canvasRect.left + rect.x}px`;
    overlay.style.top = `${canvasRect.top + rect.y}px`;
    overlay.style.width = `${rect.width}px`;
    overlay.style.height = `${rect.height}px`;
    overlay.style.display = 'block';
  }

  // Optional: border
  ctx.strokeStyle = 'blue';
  ctx.lineWidth = 2;
  ctx.strokeRect(rect.x, rect.y, rect.width, rect.height);

  ctx.restore();
}

const fixedRect = {
  x: 360,
  y: 115,
  width: 80,
  height: 171
};

// Movable box
const movableRect = {
  x: 650,
  y: 160,
  width: 100,
  height: 60,
  isDragging: false,
  offsetX: 0,
  offsetY: 0
};

function isOverlapping(rect1, rect2) {
  return !(
    rect1.x + rect1.width < rect2.x ||
    rect1.x > rect2.x + rect2.width ||
    rect1.y + rect1.height < rect2.y ||
    rect1.y > rect2.y + rect2.height
  );
}

function getSideDistances(fixed, moving) {
  const distances = {};
  // console.log('[DEBUG] fixedRect:', fixed);
  // console.log('[DEBUG] movableRect:', moving);
  distances.Rear = (moving.y + moving.height <= fixed.y &&
    moving.x + moving.width >= fixed.x &&
    moving.x <= fixed.x + fixed.width)
    ? fixed.y - (moving.y + moving.height) : Infinity;

  distances.Front = (moving.y >= fixed.y + fixed.height &&
    moving.x + moving.width >= fixed.x &&
    moving.x <= fixed.x + fixed.width)
    ? moving.y - (fixed.y + fixed.height) : Infinity;

  distances.Right = (moving.x + moving.width <= fixed.x &&
    moving.y + moving.height >= fixed.y &&
    moving.y <= fixed.y + fixed.height)
    ? fixed.x - (moving.x + moving.width) : Infinity;

  distances.Left = (moving.x >= fixed.x + fixed.width &&
    moving.y + moving.height >= fixed.y &&
    moving.y <= fixed.y + fixed.height)
    ? moving.x - (fixed.x + fixed.width) : Infinity;
  // console.log('[DEBUG] distances:', distances);
  return distances;
}

function drawSideAlerts(distances, closeThreshold) {
  ctx.strokeStyle = 'red';
  ctx.lineWidth = 4;
  if (distances.Rear <= closeThreshold) drawArrow(fixedRect.x + fixedRect.width / 2, fixedRect.y, 0, -1);
  if (distances.Front <= closeThreshold) drawArrow(fixedRect.x + fixedRect.width / 2, fixedRect.y + fixedRect.height, 0, 1);
  if (distances.Right <= closeThreshold) drawArrow(fixedRect.x, fixedRect.y + fixedRect.height / 2, -1, 0);
  if (distances.Left <= closeThreshold) drawArrow(fixedRect.x + fixedRect.width, fixedRect.y + fixedRect.height / 2, 1, 0);
}

function drawArrow(x, y, dx, dy) {
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x + dx * 20, y + dy * 20);
  ctx.stroke();

  ctx.beginPath();
  if (dx !== 0) {
    ctx.moveTo(x + dx * 20, y);
    ctx.lineTo(x + dx * 15, y - 5);
    ctx.lineTo(x + dx * 15, y + 5);
  } else {
    ctx.moveTo(x, y + dy * 20);
    ctx.lineTo(x - 5, y + dy * 15);
    ctx.lineTo(x + 5, y + dy * 15);
  }
  ctx.fillStyle = 'red';
  ctx.fill();
}

function handleCrashBitPulse(crash_side_value, isActive) {
  if (isActive) {
    crash_status |= crash_side_value;
  } else {
    crash_status &= ~crash_side_value;
  }
  // setApiValue(InjectionCrashType_API, crash_status)
  console.log(`[DEBUG][Crash Value][${isActive ? 'Set' : 'Reset'}] ${crash_side_value} => Crash Status (uint8) = ${crash_status} = ${crashStatusBinary(crash_status)}`);
}

function handleRadarInRange(side, warning_side_value, isRangeDectect) {
  if (isRangeDectect) {
    warning_status = warning_side_value;
  } else {
    warning_status = 2;
  }
  // setApiValue(RadarSensorInRange_API, warning_status)
  console.log(`[DEBUG][Warning Value][${isRangeDectect ? 'Set' : 'Reset'}] ${warning_side_value} => warning range Status (uint8) = ${warning_status} = ${detector.rangeValueMapping[warning_status]} `);
}

// Optional: show binary representation for debugging
function crashStatusBinary(val) {
    return 'b' + val.toString(2).padStart(8, '0');
}


function drawScene() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  drawCarImage(fixedRect.x, fixedRect.y, fixedRect.width, fixedRect.height);

  
  // Draw movable object car
  // Determine file extension
  const ext = movableImage.src.split('.').pop().toLowerCase();
  const isAnimated = ['gif', 'webp'].includes(ext);
 
  // Conditionally draw or hide overlay
  if (isAnimated) {
    drawMovableObjectImage(movableRect); // will render via overlay <img>
  } else {
    hideMovableOverlay();                // hide overlay if switching back
    drawMovableObjectImage(movableRect); // draw directly on canvas
  }
  
  const closeThreshold = parseInt(closeSlider.value);
  const crashThreshold = parseInt(crashSlider.value);

  closeValue.textContent = closeThreshold;
  crashValue.textContent = crashThreshold;

  const distances = getSideDistances(fixedRect, movableRect);
  const closest = Math.min(...Object.values(distances));
  
  let status = 'safe';

  if (isOverlapping(fixedRect, movableRect)) {
    status = 'crash';
  } else if (Object.values(distances).some(d => d <= crashThreshold)) {
    status = 'crash';
  } else if (Object.values(distances).some(d => d <= closeThreshold)) {
    status = 'close';
  }

  
  // Alerts
  if (status === 'crash') {
    if (!playedCrash) {
      crashSound.play();
      playedCrash = true;
    }
    flash = !flash;
    ctx.fillStyle = flash ? 'red' : 'darkred';
    proximityFill.style.width = '100%';
    proximityFill.style.background = 'red';
  } else if (status === 'close') {
    if (!playedClose) {
      closeSound.play();
      playedClose = true;
    }
    ctx.fillStyle = 'orange';
    const percent = 1 - (closest / closeThreshold);
    proximityFill.style.width = `${percent * 100}%`;
    proximityFill.style.background = 'yellow';
  } else {
    ctx.fillStyle = 'blue';
    proximityFill.style.width = '0%';
    playedClose = false;
    playedCrash = false;
  }
  
  drawSideAlerts(distances, closeThreshold);
  
  ctx.font = '16px Arial';
  ctx.fillStyle = status === 'crash' ? 'red' : (status === 'close' ? 'orange' : 'green');
  ctx.textAlign = 'left'; // Reset alignment
  
  ctx.fillText(`Status: ${status.toUpperCase()}`, 24, 30);
  
  let y = 50;
  for (const side in distances) {
    if (distances[side] !== Infinity) {
      ctx.fillText(`${side}: ${distances[side].toFixed(1)} cm`, 24, y);
      y += 20;
    }
  }
  
  // === Trigger crash bit pulses when appropriate ===
  detector.processCollision(status, distances);
  detector.processCheckingInRange(status, distances);
}

function animate() {
  drawScene();
  requestAnimationFrame(animate);
}

// === Helpers ===
function getMousePos(e) {
  const rect = canvas.getBoundingClientRect();
  return { x: e.clientX - rect.left, y: e.clientY - rect.top };
}
function getTouchPos(touch) {
  const rect = canvas.getBoundingClientRect();
  return { x: touch.clientX - rect.left, y: touch.clientY - rect.top };
}
function isInside(pos, rect) {
  return pos.x >= rect.x && pos.x <= rect.x + rect.width &&
         pos.y >= rect.y && pos.y <= rect.y + rect.height;
}

animate();

// === Mouse Events ===
canvas.addEventListener('mousedown', (e) => {
  const pos = getMousePos(e);
  if (isInside(pos, movableRect)) {
    movableRect.isDragging = true;
    movableRect.offsetX = pos.x - movableRect.x;
    movableRect.offsetY = pos.y - movableRect.y;
    canvas.style.cursor = 'grabbing';
  }
});
canvas.addEventListener('mousemove', (e) => {
  if (movableRect.isDragging) {
    const pos = getMousePos(e);
    movableRect.x = pos.x - movableRect.offsetX;
    movableRect.y = pos.y - movableRect.offsetY;
  }
});
canvas.addEventListener('mouseup', () => {
  movableRect.isDragging = false;
  canvas.style.cursor = 'grab';
});
canvas.addEventListener('mouseleave', () => movableRect.isDragging = false);

// === Touch Support ===
canvas.addEventListener('touchstart', (e) => {
  const touch = e.touches[0];
  const pos = getTouchPos(touch);
  if (isInside(pos, movableRect)) {
    movableRect.isDragging = true;
    movableRect.offsetX = pos.x - movableRect.x;
    movableRect.offsetY = pos.y - movableRect.y;
  }
});
canvas.addEventListener('touchmove', (e) => {
  const touch = e.touches[0];
  if (movableRect.isDragging) {
    const pos = getTouchPos(touch);
    movableRect.x = pos.x - movableRect.offsetX;
    movableRect.y = pos.y - movableRect.offsetY;
  }
});
canvas.addEventListener('touchend', () => movableRect.isDragging = false);
