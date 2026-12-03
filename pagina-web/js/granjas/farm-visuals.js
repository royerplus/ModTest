'use strict';

const FarmVisuals = (() => {
  const cache = new Map();
  const flows = new Map();
  const icons = new Map();
  const materials = { ...FarmPlans.materials, grass: {} };
  const shapes = {
    lantern: [
      [5, 0, 5, 11, 7, 11, 'lanternBody'],
      [6, 7, 6, 10, 9, 10, 'lanternCollar']
    ],
    chest: [
      [1, 0, 1, 15, 9.5, 15, 'chest'],
      [1, 9.5, 1, 15, 14, 15, 'chestLid'],
      [7, 7, 15, 9, 11, 16, 'latch']
    ],
    hopper: [
      [4, 4, 4, 12, 10, 12, 'hopperFunnel'],
      [2, 10, 2, 14, 12, 14, 'hopperInside'],
      [0, 10, 0, 16, 16, 16, 'hopperRim']
    ],
    cactus: [[1, 0, 1, 15, 16, 15, 'cactus']],
    bed: [
      [0, 0, 0, 3, 3, 3, 'bedLeg'],
      [29, 0, 0, 32, 3, 3, 'bedLeg'],
      [0, 0, 13, 3, 3, 16, 'bedLeg'],
      [29, 0, 13, 32, 3, 16, 'bedLeg'],
      [0, 3, 0, 16, 9, 16, 'bedHead'],
      [16, 3, 0, 32, 9, 16, 'bedFoot']
    ],
    sign: [
      [7, 0, 7, 9, 8, 9, 'signPost'],
      [1, 8, 7, 15, 16, 9, 'signBoard']
    ]
  };
  const hopperOutlets = {
    0: [6, 0, 6, 10, 4, 10, 'hopperSpout'],
    2: [6, 4, 0, 10, 8, 5, 'hopperSpout'],
    3: [6, 4, 11, 10, 8, 16, 'hopperSpout'],
    4: [0, 4, 6, 5, 8, 10, 'hopperSpout'],
    5: [11, 4, 6, 16, 8, 10, 'hopperSpout']
  };
  const chestRotations = {
    north: (x, z) => [16 - x, 16 - z],
    east: (x, z) => [z, 16 - x],
    west: (x, z) => [16 - z, x]
  };

  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
  const mix = (start, end, t) => start + (end - start) * t;
  const ease = (t) => 1 - (1 - t) ** 3;
  const ink = new Map();

  function shade(color, factor) {
    const key = `${color}/${factor}`;
    if (!ink.has(key)) {
      const value = parseInt(color.slice(1), 16);
      const channels = [value >> 16, (value >> 8) & 255, value & 255];
      ink.set(key, `rgb(${channels.map((channel) => Math.round(clamp(channel * factor, 0, 255))).join(',')})`);
    }
    return ink.get(key);
  }

  function projection(angle, pitch) {
    const angleSine = Math.sin(angle);
    const angleCosine = Math.cos(angle);
    const pitchSine = Math.sin(pitch);
    const pitchCosine = Math.cos(pitch);
    return {
      fromEast: angleSine >= 0,
      fromSouth: angleCosine >= 0,
      at(x, y, z) {
        const distance = x * angleSine + z * angleCosine;
        return [x * angleCosine - z * angleSine, distance * pitchSine - y * pitchCosine,
          distance * pitchCosine + y * pitchSine];
      }
    };
  }

  function projectBounds(farm, project, padding = 0) {
    const corners = [];
    for (const x of [-padding, farm.width + padding]) {
      for (const z of [-padding, farm.depth + padding]) {
        corners.push(project.at(x, 0, z));
        corners.push(project.at(clamp(x, 0, farm.width), farm.height, clamp(z, 0, farm.depth)));
      }
    }
    const left = Math.min(...corners.map((point) => point[0]));
    const right = Math.max(...corners.map((point) => point[0]));
    const top = Math.min(...corners.map((point) => point[1]));
    const bottom = Math.max(...corners.map((point) => point[1]));
    return { x: (left + right) / 2, y: (top + bottom) / 2, width: right - left, height: bottom - top };
  }

  function trace(ctx, points) {
    ctx.beginPath();
    ctx.moveTo(...points[0]);
    for (let index = 1; index < points.length; index += 1) ctx.lineTo(...points[index]);
    ctx.closePath();
  }

  function segment(ctx, start, end) {
    ctx.beginPath();
    ctx.moveTo(...start);
    ctx.lineTo(...end);
    ctx.stroke();
  }

  function drawGrid(ctx, farm, point, pad, ground) {
    const xMax = farm.width + pad;
    const zMax = farm.depth + pad;
    const corners = [point(-pad, 0, -pad), point(xMax, 0, -pad), point(xMax, 0, zMax), point(-pad, 0, zMax)];
    trace(ctx, corners.map(([x, y]) => [x, y + ground * 0.17]));
    ctx.fillStyle = '#0a0e12';
    ctx.fill();
    trace(ctx, corners);
    ctx.fillStyle = '#1b2227';
    ctx.fill();
    trace(ctx, [point(0, 0, 0), point(farm.width, 0, 0), point(farm.width, 0, farm.depth), point(0, 0, farm.depth)]);
    ctx.fillStyle = '#242e34';
    ctx.fill();
    ctx.lineWidth = 1;
    ctx.strokeStyle = '#3c494f';
    for (let x = -pad; x <= xMax; x += 1) segment(ctx, point(x, 0, -pad), point(x, 0, zMax));
    for (let z = -pad; z <= zMax; z += 1) segment(ctx, point(-pad, 0, z), point(xMax, 0, z));
    ctx.strokeStyle = '#74838a';
    trace(ctx, [point(0, 0, 0), point(farm.width, 0, 0), point(farm.width, 0, farm.depth), point(0, 0, farm.depth)]);
    ctx.stroke();
  }

  function faceFrom(vertices, side, block, amount, project, texture, surface = '') {
    const world = vertices.map((vertex) => project.at(...vertex));
    const depth = (world[0][2] + world[1][2] + world[2][2] + world[3][2]) * 0.25;
    return { world, depth, block, texture, side, amount, surface };
  }

  function addPlant(faces, block, amount, project, local) {
    const bottom = block.material === 'wheat' ? -1 : 0;
    if (block.material === 'wheat') {
      // Modelo oficial de cultivos (# en cuadrícula: 4 planos paralelos a 4 px del borde).
      for (const x of [4, 12]) {
        faces.push(faceFrom([
          local(x, bottom + 16, 0), local(x, bottom + 16, 16),
          local(x, bottom, 16), local(x, bottom, 0)
        ], 3, block, amount, project, block.material));
      }
      for (const z of [4, 12]) {
        faces.push(faceFrom([
          local(0, bottom + 16, z), local(16, bottom + 16, z),
          local(16, bottom, z), local(0, bottom, z)
        ], 3, block, amount, project, block.material));
      }
    } else {
      // Planos de follaje cruzados en X (modelo oficial de caña de azúcar).
      for (const [x, z] of [[1, 1], [1, 15]]) {
        const farZ = 16 - z;
        faces.push(faceFrom([
          local(x, bottom + 16, z), local(15, bottom + 16, farZ),
          local(15, bottom, farZ), local(x, bottom, z)
        ], 3, block, amount, project, block.material));
      }
    }
    const floor = bottom + 0.17;
    faces.push(faceFrom([
      local(1, floor, 1), local(15, floor, 1), local(15, floor, 15), local(1, floor, 15)
    ], 0, block, amount, project, null));
  }

  function chestBoxes(direction) {
    const rotate = chestRotations[direction];
    if (!rotate) return shapes.chest;
    return shapes.chest.map(([x0, y0, z0, x1, y1, z1, texture]) => {
      const [xA, zA] = rotate(x0, z0);
      const [xB, zB] = rotate(x1, z1);
      return [Math.min(xA, xB), y0, Math.min(zA, zB), Math.max(xA, xB), y1, Math.max(zA, zB), texture];
    });
  }

  function addFaces(faces, block, amount, project, solid, waterLevels) {
    const material = materials[block.material];
    const size = 0.64 + 0.36 * amount;
    const inset = (1 - size) / 2;
    const toX = (x) => block.x + inset + x * size / 16;
    const toZ = (z) => block.z + inset + z * size / 16;
    const toY = (y) => block.y + (1 - amount) * 0.52 + y * size / 16;
    if (material.shape === 'wheat' || material.shape === 'cane') {
      addPlant(faces, block, amount, project, (x, y, z) => [toX(x), toY(y), toZ(z)]);
      return;
    }
    const direction = block.states?.['minecraft:cardinal_direction'] ?? 'south';
    let boxes = shapes[material.shape] || [[0, 0, 0, 16, 16 * (block.height ?? material.height ?? 1), 16, block.material]];
    if (material.shape === 'chest') boxes = chestBoxes(direction);
    if (material.shape === 'hopper') {
      boxes = [...shapes.hopper, hopperOutlets[block.states?.facing_direction] ?? hopperOutlets[0]];
    }
    const xNeighbor = `${block.x + (project.fromEast ? 1 : -1)},${block.y},${block.z}`;
    const zNeighbor = `${block.x},${block.y},${block.z + (project.fromSouth ? 1 : -1)}`;
    const occluded = !material.shape && amount >= 0.999 ? [
      solid.has(`${block.x},${block.y + 1},${block.z}`),
      solid.has(xNeighbor),
      solid.has(zNeighbor)
    ] : [];
    const water = block.material === 'water' && amount >= 0.999;
    const waterX = water ? waterLevels.get(xNeighbor) ?? 0 : 0;
    const waterZ = water ? waterLevels.get(zNeighbor) ?? 0 : 0;
    const frontSide = direction === (project.fromEast ? 'east' : 'west') ? 1
      : direction === (project.fromSouth ? 'south' : 'north') ? 2 : -1;
    for (const [x0, y0, z0, x1, y1, z1, texture] of boxes) {
      const xLow = toX(x0);
      const xHigh = toX(x1);
      const zLow = toZ(z0);
      const zHigh = toZ(z1);
      const yLow = toY(y0);
      const yHigh = toY(y1);
      const xBottom = waterX ? toY(waterX * 16) : yLow;
      const zBottom = waterZ ? toY(waterZ * 16) : yLow;
      const xSide = project.fromEast ? xHigh : xLow;
      const zSide = project.fromSouth ? zHigh : zLow;
      const coords = [
        [[xLow, yHigh, zLow], [xHigh, yHigh, zLow], [xHigh, yHigh, zHigh], [xLow, yHigh, zHigh]],
        [[xSide, yHigh, zLow], [xSide, yHigh, zHigh], [xSide, xBottom, zHigh], [xSide, xBottom, zLow]],
        [[xLow, yHigh, zSide], [xHigh, yHigh, zSide], [xHigh, zBottom, zSide], [xLow, zBottom, zSide]]
      ];
      if (xBottom >= yHigh) occluded[1] = true;
      if (zBottom >= yHigh) occluded[2] = true;
      coords.forEach((vertices, side) => {
        if (occluded[side]) return;
        const surface = block.visualOnly && water ? 'flow' :
          material.shape === 'chest' && side === frontSide ? 'front' : '';
        faces.push(faceFrom(vertices, side, block, amount, project, texture, surface));
      });
    }
    if (material.shape === 'lantern') {
      // Anilla superior del farol (2 planos cruzados con el eslabón real de lantern.png).
      const local = (x, y, z) => [toX(x), toY(y), toZ(z)];
      for (const [x0, z0, x1, z1] of [[6.5, 6.5, 9.5, 9.5], [6.5, 9.5, 9.5, 6.5]]) {
        faces.push(faceFrom([
          local(x0, 12, z0), local(x1, 12, z1),
          local(x1, 9, z1), local(x0, 9, z0)
        ], 3, block, amount, project, 'lanternChain'));
      }
    }
  }

  function paintTexture(ctx, image, points) {
    const width = image.width;
    const height = image.height;
    const [[x0, y0], [x1, y1], , [x3, y3]] = points;
    ctx.save();
    ctx.transform((x1 - x0) / width, (y1 - y0) / width, (x3 - x0) / height, (y3 - y0) / height, x0, y0);
    ctx.drawImage(image, 0, 0);
    ctx.restore();
  }

  function paintFace(ctx, face, point) {
    face.points = face.world.map(point);
    if (face.texture) {
      face.bitmap = FarmTextures.face(face.texture, face.side, face.surface);
      paintTexture(ctx, face.bitmap.canvas, face.points);
    }
    return face.points;
  }

  function sortFaces(a, b) {
    return a.depth - b.depth || b.side - a.side;
  }

  function drawGround(ctx, farm, project, point) {
    const solid = new Set();
    const blocks = [];
    for (let z = -1; z <= farm.depth; z += 1) {
      for (let x = -1; x <= farm.width; x += 1) {
        solid.add(`${x},-1,${z}`);
        blocks.push({ x, y: -1, z, material: 'grass' });
      }
    }
    const faces = [];
    blocks.forEach((block) => addFaces(faces, block, 1, project, solid));
    faces.sort(sortFaces);
    faces.forEach((face) => paintFace(ctx, face, point));
  }

  function flowingWater(farm) {
    if (flows.has(farm.id)) return flows.get(farm.id);
    const zones = Array.isArray(farm.flow) ? farm.flow : [farm.flow];
    const allBlocks = [];
    for (const zone of zones) {
      const { step, y, xMin, xMax, zMin, zMax } = zone;
      const cells = farm.steps[step].blocks
        .filter((block) => block.material === 'water' && block.y === y)
        .map(({ x, z }) => ({ x, z, distance: 0 }));
      const occupied = new Set(farm.blocks.filter((block) => block.y === y).map((block) => block.key));
      const directions = [[0, 1], [1, 0], [-1, 0], [0, -1]];
      for (let i = 0; i < cells.length; i += 1) {
        const cell = cells[i];
        if (cell.distance === 7) continue;
        for (const [dx, dz] of directions) {
          const x = cell.x + dx;
          const z = cell.z + dz;
          const key = `${x},${y},${z}`;
          if (x < xMin || x > xMax || z < zMin || z > zMax || occupied.has(key)) continue;
          occupied.add(key);
          cells.push({ x, z, distance: cell.distance + 1 });
        }
      }
      for (const { x, z, distance } of cells) {
        if (distance > 0) {
          allBlocks.push({
            x, y, z, step, material: 'water', height: (8 - distance) / 9, visualOnly: true, distance
          });
        }
      }
    }
    flows.set(farm.id, allBlocks);
    return allBlocks;
  }

  function drawScene(ctx, width, height, farm, project, camera, baseScale, progress, targetStep, selection, slide = null) {
    const gallery = Boolean(slide);
    const scale = baseScale * camera.zoom;
    const projectPoint = ([u, v]) => [(u - camera.x) * scale + width / 2, (v - camera.y) * scale + height / 2];
    const point = (x, y, z) => projectPoint(project.at(x, y, z));
    const glow = ctx.createRadialGradient(width * 0.53, height * 0.62, 0, width * 0.53, height * 0.62, width * 0.64);
    glow.addColorStop(0, gallery ? '#789c99' : '#222d31');
    glow.addColorStop(0.58, gallery ? '#405c60' : '#151b20');
    glow.addColorStop(1, gallery ? '#2a4049' : '#101318');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);
    ctx.imageSmoothingEnabled = false;
    if (gallery) drawGround(ctx, farm, project, projectPoint);
    else drawGrid(ctx, farm, point, 2, scale);

    const blocksToDraw = [];
    const solid = new Set();
    farm.steps.forEach(({ blocks }, stepIndex) => {
      const phase = clamp(progress - stepIndex, 0, 1);
      if (phase === 0) return;
      blocks.forEach((block, index) => {
        if (slide?.cutaway && block.z === farm.depth - 1 && block.y > 0) return;
        const delay = blocks.length > 1 ? 0.54 * index / (blocks.length - 1) : 0;
        const amount = ease(clamp((phase - delay) / (1 - delay), 0, 1));
        if (amount <= 0) return;
        blocksToDraw.push({ block, amount });
        const material = materials[block.material];
        if (amount >= 0.999 && !material.shape && !material.height && !material.transparent) solid.add(block.key);
      });
    });
    if (farm.flow) {
      for (const block of flowingWater(farm)) {
        if (progress <= block.step) continue;
        const delay = 0.3 + 0.075 * block.distance;
        const amount = ease(clamp((progress - block.step - delay) / (1 - delay), 0, 1));
        if (amount > 0) blocksToDraw.push({ block, amount });
      }
    }
    const waterLevels = new Map();
    for (const { block, amount } of blocksToDraw) {
      if (block.material === 'water' && amount >= 0.999) {
        waterLevels.set(`${block.x},${block.y},${block.z}`, block.height ?? materials.water.height);
      }
    }
    const faces = [];
    blocksToDraw.forEach(({ block, amount }) => addFaces(faces, block, amount, project, solid, waterLevels));
    faces.sort(sortFaces);

    for (const face of faces) {
      const { block, amount, texture } = face;
      const current = block.step === targetStep && !block.visualOnly;
      if (!texture && !current) continue;
      const selected = current && selection && (selection.key ? block.key === selection.key : block.material === selection.material);
      const dim = selection && !selected;
      ctx.globalAlpha = amount * (dim ? 0.47 : 1);
      const points = paintFace(ctx, face, projectPoint);
      const plant = texture === 'wheat' || texture === 'cane' || texture === 'lanternChain';
      if (plant || !current) continue;
      trace(ctx, points);
      ctx.lineWidth = selected ? 1.65 : 0.8;
      ctx.strokeStyle = selected ? '#fff1bf' : shade(farm.accent, 0.83);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    return faces;
  }

  function materialIcon(material) {
    if (!icons.has(material)) {
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 40;
      const ctx = canvas.getContext('2d');
      ctx.imageSmoothingEnabled = false;
      const project = projection(0.72, 0.62);
      const isBed = material === 'bed';
      const [x, y] = project.at(isBed ? 1.0 : 0.5, isBed ? 0.3 : 0.5, 0.5);
      const scale = isBed ? 16 : 24;
      const faces = [];
      addFaces(faces, { x: 0, y: 0, z: 0, material }, 1, project, new Set(), new Map());
      faces.sort(sortFaces);
      faces.forEach((face) => paintFace(ctx, face, ([u, v]) => [20 + (u - x) * scale, 20 + (v - y) * scale]));
      icons.set(material, canvas.toDataURL());
    }
    return icons.get(material);
  }

  function artwork(farm, slide) {
    const key = `${farm.id}/${slide.label}`;
    if (!cache.has(key)) {
      const canvas = document.createElement('canvas');
      canvas.width = 960;
      canvas.height = 600;
      const ctx = canvas.getContext('2d');
      const project = projection(slide.angle, slide.pitch ?? 0.59);
      const bounds = projectBounds(farm, project, 1);
      const scale = Math.min(canvas.width * 0.88 / bounds.width, canvas.height * 0.8 / bounds.height);
      drawScene(ctx, canvas.width, canvas.height, farm, project, { ...bounds, zoom: 1 }, scale,
        slide.through ?? farm.steps.length, -1, null, slide);
      cache.set(key, canvas.toDataURL('image/webp', 0.92));
    }
    const image = document.createElement('img');
    image.src = cache.get(key);
    image.alt = `${farm.name} · ${slide.caption}`;
    image.width = 960;
    image.height = 600;
    image.decoding = 'async';
    return image;
  }

  function hits(face, x, y) {
    if (!face.bitmap) return false;
    const [[ax, ay], [bx, by], , [dx, dy]] = face.points;
    const ux = bx - ax;
    const uy = by - ay;
    const vx = dx - ax;
    const vy = dy - ay;
    const determinant = ux * vy - uy * vx;
    if (Math.abs(determinant) < 0.001) return false;
    const u = ((x - ax) * vy - (y - ay) * vx) / determinant;
    const v = (ux * (y - ay) - uy * (x - ax)) / determinant;
    if (u < 0 || u >= 1 || v < 0 || v >= 1) return false;
    const { width, height, alpha } = face.bitmap;
    return alpha[Math.floor(v * height) * width + Math.floor(u * width)] > 80;
  }

  function viewer(canvas, farm) {
    const ctx = canvas.getContext('2d');
    const overview = { angle: 0.71, pitch: 0.63, zoom: 1, panX: 0, panY: 0, lock: 0, ax: 0, ay: 0, az: 0 };
    const zoomMin = 0.62;
    const zoomMax = 4.3;
    let freeView = overview;
    const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
    let pose = overview;
    let cameraTarget = overview;
    let cameraStart = overview;
    let cameraTime = 0;
    let cameraDuration = 0;
    let progress = 0;
    let progressStart = 0;
    let progressTime = 0;
    let duration = 0;
    let step = -1;
    let selection = null;
    let faces = [];
    let timer = 0;

    function schedule() {
      if (!timer) timer = requestAnimationFrame(frame);
    }

    function frame(now) {
      timer = 0;
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      if (!width || !height) return;
      const dpr = Math.min(2, devicePixelRatio || 1);
      const pixelWidth = Math.round(width * dpr);
      const pixelHeight = Math.round(height * dpr);
      if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
        canvas.width = pixelWidth;
        canvas.height = pixelHeight;
      }
      ctx.setTransform(pixelWidth / width, 0, 0, pixelHeight / height, 0, 0);
      const timeline = duration ? clamp((now - progressTime) / duration, 0, 1) : 1;
      const movement = cameraDuration ? clamp((now - cameraTime) / cameraDuration, 0, 1) : 1;
      progress = mix(progressStart, step + 1, timeline);
      if (movement === 1) pose = cameraTarget;
      else {
        const eased = ease(movement);
        pose = Object.fromEntries(Object.keys(cameraTarget).map((key) => [key, mix(cameraStart[key], cameraTarget[key], eased)]));
      }
      const project = projection(pose.angle, pose.pitch);
      const bounds = projectBounds(farm, project, 2);
      const [anchorX, anchorY] = project.at(pose.ax, pose.ay, pose.az);
      const camera = {
        x: mix(bounds.x, anchorX, pose.lock) + pose.panX,
        y: mix(bounds.y, anchorY, pose.lock) + pose.panY,
        zoom: pose.zoom
      };
      faces = drawScene(ctx, width, height, farm, project, camera, fitScale(bounds, width, height), progress, step, selection);
      if (timeline < 1 || movement < 1) schedule();
    }

    function fitScale(bounds, width, height) {
      return Math.min(width * 0.96 / bounds.width, height * 0.94 / bounds.height);
    }

    function moveCamera(next, animate) {
      cameraStart = pose;
      cameraTime = performance.now();
      cameraDuration = animate && !reducedMotion.matches ? 360 : 0;
      cameraTarget = next;
      schedule();
    }

    function moveFreely(next, animate = false) {
      if (!selection) freeView = next;
      moveCamera(next, animate);
    }

    function focus(target) {
      if (!target && !selection) {
        schedule();
        return;
      }
      selection = target;
      if (!selection) {
        moveCamera({ ...freeView, ax: pose.ax, ay: pose.ay, az: pose.az }, true);
        return;
      }
      const project = projection(cameraTarget.angle, cameraTarget.pitch);
      const blocks = farm.steps[step].blocks.filter((block) => selection.key ? block.key === selection.key : block.material === selection.material);
      const centers = blocks.map(({ x, y, z }) => [x + 0.5, y + 0.49, z + 0.5]);
      const projections = centers.map((center) => project.at(...center));
      const extent = (axis) => {
        const values = projections.map((point) => point[axis]);
        return Math.max(...values) - Math.min(...values);
      };
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      const scale = fitScale(projectBounds(farm, project, 2), width, height);
      const zoom = scale ? clamp(Math.min(width * 0.8 / ((extent(0) + 2.3) * scale),
        height * 0.77 / ((extent(1) + 2.3) * scale)), 1, 2.75) : 1;
      const [ax, ay, az] = [0, 1, 2].map((axis) => centers.reduce((sum, center) => sum + center[axis], 0) / centers.length);
      const lock = zoom > 1.02 ? 1 : 0;
      if (!pose.lock) pose = { ...pose, ax, ay, az };
      moveCamera({ ...cameraTarget, zoom, ax, ay, az, lock, panX: 0, panY: 0 }, true);
    }

    function cameraScale() {
      const project = projection(cameraTarget.angle, cameraTarget.pitch);
      return fitScale(projectBounds(farm, project, 2), canvas.clientWidth, canvas.clientHeight);
    }

    function panOffsets(dx, dy) {
      const limit = Math.max(farm.width, farm.depth) * 0.8;
      return {
        panX: clamp(cameraTarget.panX + dx, -limit, limit),
        panY: clamp(cameraTarget.panY + dy, -limit, limit)
      };
    }

    const resize = new ResizeObserver(schedule);
    resize.observe(canvas);
    return {
      showStep(index) {
        progressStart = progress;
        progressTime = performance.now();
        const distance = Math.abs(index + 1 - progressStart);
        duration = reducedMotion.matches || distance === 0 ? 0 : Math.min(1120, 300 + distance * 240);
        step = index;
        focus(null);
      },
      focus,
      rotate(yaw, tilt) {
        const angle = cameraTarget.angle + yaw;
        const pitch = clamp(cameraTarget.pitch + tilt, 0.22, 1.43);
        if (angle !== cameraTarget.angle || pitch !== cameraTarget.pitch) moveFreely({ ...cameraTarget, angle, pitch });
      },
      pan(dx, dy) {
        const scale = cameraScale() * cameraTarget.zoom;
        if (scale && (dx || dy)) moveFreely({ ...cameraTarget, ...panOffsets(-dx / scale, -dy / scale) });
      },
      zoom(multiplier, clientX, clientY, animate = false) {
        const zoom = clamp(cameraTarget.zoom * multiplier, zoomMin, zoomMax);
        if (zoom === cameraTarget.zoom) return;
        let shift = {};
        const scale = cameraScale();
        if (scale && Number.isFinite(clientX) && Number.isFinite(clientY)) {
          const rect = canvas.getBoundingClientRect();
          const delta = (1 / cameraTarget.zoom - 1 / zoom) / scale;
          shift = panOffsets((clientX - rect.left - canvas.clientWidth / 2) * delta, (clientY - rect.top - canvas.clientHeight / 2) * delta);
        }
        moveFreely({ ...cameraTarget, ...shift, zoom }, animate);
      },
      reset() {
        selection = null;
        freeView = overview;
        moveCamera({ ...overview, ax: pose.ax, ay: pose.ay, az: pose.az }, true);
      },
      cameraState() {
        return {
          moved: freeView !== overview,
          canZoomIn: cameraTarget.zoom < zoomMax,
          canZoomOut: cameraTarget.zoom > zoomMin
        };
      },
      pick(clientX, clientY) {
        const rect = canvas.getBoundingClientRect();
        for (let index = faces.length - 1; index >= 0; index -= 1) {
          const { block, amount } = faces[index];
          if (!block.visualOnly && amount > 0.5 && hits(faces[index], clientX - rect.left, clientY - rect.top)) {
            return block.step === step ? block : null;
          }
        }
        return null;
      },
      destroy() {
        resize.disconnect();
        cancelAnimationFrame(timer);
      }
    };
  }

  return { artwork, materialIcon, viewer };
})();
