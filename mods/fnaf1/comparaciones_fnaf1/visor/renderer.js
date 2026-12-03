/* Local orthographic viewer for posed Bedrock cubes. No runtime dependencies. */
(() => {
  'use strict';

  const RADIANS = Math.PI / 180;
  const HOME = { yaw: 24, pitch: 9, zoom: 1, panX: 0, panY: 0 };
  const VIEWS = { front: [0, 0], three: [24, 9], side: [90, 0], back: [180, 0] };
  const CORNERS = [[0, 0], [1, 0], [1, 1], [0, 1]];
  const TRIANGLES = [0, 1, 2, 0, 2, 3];
  const FLOATS_PER_VERTEX = 20;
  const clamp = (v, low, high) => Math.max(low, Math.min(high, v));
  const delta = (a, b) => a.map((v, i) => v - b[i]);

  const vertexSource = `
    precision highp float;
    attribute vec3 aPosition, aNormal, aSideU, aSideV;
    attribute vec2 aCorner, aMeta;
    attribute vec4 aRect;
    uniform vec3 uRight, uUp, uFront, uCenter;
    uniform vec2 uHalfViewport, uPan;
    uniform float uPixels, uDepth;
    varying vec2 vCorner, vAltitude, vMeta;
    varying vec3 vNormal;
    varying vec4 vRect;
    void main() {
      vec3 p = aPosition - uCenter;
      vec2 projected = vec2(dot(p,uRight), dot(p,uUp)) * uPixels;
      gl_Position = vec4(projected / uHalfViewport + uPan, -dot(p,uFront) / uDepth, 1.0);
      vec2 sideU = vec2(dot(aSideU,uRight), dot(aSideU,uUp)) * uPixels;
      vec2 sideV = vec2(dot(aSideV,uRight), dot(aSideV,uUp)) * uPixels;
      float area = abs(sideU.x * sideV.y - sideU.y * sideV.x);
      vAltitude = area / max(vec2(length(sideV), length(sideU)), vec2(0.0001));
      vCorner = aCorner;
      vNormal = aNormal;
      vRect = aRect;
      vMeta = aMeta;
    }`;

  const fragmentSource = `
    precision highp float;
    uniform sampler2D uAtlas;
    uniform vec2 uTextureSize;
    uniform vec3 uRight, uUp, uFront;
    uniform float uSelected, uStroke;
    uniform bool uClay, uEdges, uPick;
    varying vec2 vCorner, vAltitude, vMeta;
    varying vec3 vNormal;
    varying vec4 vRect;
    void main() {
      vec2 endUV = vRect.xy + vRect.zw;
      vec2 atlasPixel = clamp(vRect.xy + vCorner * vRect.zw,
        min(vRect.xy,endUV)+0.001, max(vRect.xy,endUV)-0.001);
      vec4 texel = texture2D(uAtlas, atlasPixel/uTextureSize);
      if (texel.a < 0.5) discard;
      if (uPick) {
        float id = vMeta.x;
        gl_FragColor = vec4(mod(id,256.0),mod(floor(id/256.0),256.0),
                            floor(id/65536.0),255.0)/255.0;
        return;
      }
      vec3 key = normalize(-0.47*uRight + 0.75*uUp + 0.64*uFront);
      vec3 fill = normalize(0.61*uRight + 0.04*uUp + 0.60*uFront);
      float diffuse = 0.47 + 0.43*max(dot(vNormal,key),0.0) + 0.15*max(dot(vNormal,fill),0.0);
      vec3 color = uClay ? vec3(0.76,0.78,0.79)*diffuse :
        texel.rgb * mix(diffuse,1.0,vMeta.y);
      bool selected = abs(vMeta.x-uSelected)<0.25;
      if (selected) color = mix(color,vec3(1.0,0.58,0.23),0.48);
      if (uEdges || selected) {
        vec2 edgeDistance = min(vCorner,1.0-vCorner)*vAltitude;
        float d = min(edgeDistance.x,edgeDistance.y);
        float width = selected ? uStroke*1.7 : uStroke;
        float line = 1.0-smoothstep(width*0.28,width+0.45,d);
        vec3 ink = selected ? vec3(1.0,0.74,0.40) : vec3(0.09,0.13,0.15);
        color = mix(color,ink,line*(selected ? 0.98 : 0.80));
      }
      gl_FragColor = vec4(color,1.0);
    }`;

  function compile(gl, type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      const message = gl.getShaderInfoLog(shader);
      gl.deleteShader(shader);
      throw new Error('Error al preparar el sombreado 3D. ' + message);
    }
    return shader;
  }

  function makeProgram(gl) {
    const vertex = compile(gl, gl.VERTEX_SHADER, vertexSource);
    const fragment = compile(gl, gl.FRAGMENT_SHADER, fragmentSource);
    const program = gl.createProgram();
    gl.attachShader(program, vertex);
    gl.attachShader(program, fragment);
    gl.linkProgram(program);
    gl.deleteShader(vertex);
    gl.deleteShader(fragment);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      const message = gl.getProgramInfoLog(program);
      gl.deleteProgram(program);
      throw new Error('Error al enlazar el sombreado 3D. ' + message);
    }
    return program;
  }

  // The ID and edge coordinates travel with each face, so rendering, inspection
  // and picking all resolve visibility using the same solid geometry and depth.
  function assemble(model) {
    const vertices = [];
    const ranges = [];
    const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
    for (const [id, cube] of model.cubes.entries()) {
      const start = vertices.length / FLOATS_PER_VERTEX;
      for (const face of cube.faces) {
        const p = face.points;
        const u = delta(p[1], p[0]), v = delta(p[3], p[0]);
        const n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]];
        const length = Math.hypot(...n);
        if (length < 1e-10) continue;
        const normal = n.map(x => x/length);
        for (const point of p) {
          for (let axis=0; axis<3; axis++) {
            min[axis] = Math.min(min[axis],point[axis]);
            max[axis] = Math.max(max[axis],point[axis]);
          }
        }
        for (const k of TRIANGLES) {
          vertices.push(...p[k], ...normal, ...CORNERS[k], ...face.uv,
                        ...u, ...v, id+1, face.emissive ? 1 : 0);
        }
      }
      ranges.push([start, vertices.length / FLOATS_PER_VERTEX - start]);
    }
    if (!vertices.length) throw new Error('El modelo no contiene caras para dibujar.');
    const center = min.map((a,i) => (a+max[i])/2);
    let radius = 0, horizontalRadius = 0;
    for (let i=0;i<vertices.length;i+=FLOATS_PER_VERTEX) {
      const x=vertices[i]-center[0], y=vertices[i+1]-center[1], z=vertices[i+2]-center[2];
      radius = Math.max(radius,Math.hypot(x,y,z));
      horizontalRadius = Math.max(horizontalRadius,Math.hypot(x,z));
    }
    return {vertices:new Float32Array(vertices), ranges, center, radius, horizontalRadius,
            halfHeight:(max[1]-min[1])/2};
  }

  class HeadRenderer {
    constructor(canvas, {onCameraChange, onPick, onError}={}) {
      this.canvas = canvas;
      this.events = {onCameraChange, onPick, onError};
      this.camera = {...HOME};
      this.options = {clay:false,edges:false,selected:null,hidden:[]};
      this.hidden = new Set();
      this.pointers = new Map();
      this.ranges = [];
      this.imageToken = 0;
      this.frame = null;
      this.disposed = false;
      this.listeners = new AbortController();
      this.gl = canvas.getContext('webgl', {alpha:true,antialias:true,depth:true,
        premultipliedAlpha:false, preserveDrawingBuffer:false});
      if (!this.gl) throw new Error('Este navegador no ha podido iniciar WebGL. Activa la aceleración gráfica para abrir el visor.');
      this.initGraphics();
      if (!canvas.hasAttribute('tabindex')) canvas.tabIndex = 0;
      canvas.style.touchAction = 'none';
      this.bindInput();
      this.resizeObserver = new ResizeObserver(() => this.invalidate());
      this.resizeObserver.observe(canvas);
      this.invalidate();
    }

    initGraphics() {
      const gl = this.gl;
      this.program = makeProgram(gl);
      this.buffer = gl.createBuffer();
      this.uniforms = {};
      for (const name of ['Right','Up','Front','Center','HalfViewport','Pan','Pixels','Depth',
                           'Atlas','TextureSize','Selected','Stroke','Clay','Edges','Pick']) {
        this.uniforms[name] = gl.getUniformLocation(this.program,'u'+name);
      }
      this.attributes = [];
      let offset=0;
      for (const [name, size] of [['Position',3],['Normal',3],['Corner',2],['Rect',4],
                                   ['SideU',3],['SideV',3],['Meta',2]]) {
        this.attributes.push([gl.getAttribLocation(this.program,'a'+name),size,offset]);
        offset+=size*4;
      }
      this.atlas = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D,this.atlas);
      for (const key of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) {
        gl.texParameteri(gl.TEXTURE_2D,key,gl.NEAREST);
      }
      for (const key of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) {
        gl.texParameteri(gl.TEXTURE_2D,key,gl.CLAMP_TO_EDGE);
      }
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,
                    new Uint8Array([189,187,177,255]));
      this.textureSize = [128,128];
      // A one-pixel framebuffer plus a translated viewport samples the clicked
      // screen pixel without allocating a second viewport-sized render target.
      this.pickFbo = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER,this.pickFbo);
      // ID bytes need an RGBA8 texture; a compact RGBA4 color buffer would round them.
      this.pickColor = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D,this.pickColor);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,this.pickColor,0);
      this.pickDepth = gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER,this.pickDepth);
      gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,1,1);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,this.pickDepth);
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE) {
        throw new Error('No se ha podido preparar la selección de cubos.');
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    }

    setModel(model) {
      if (this.disposed) return;
      this.model = model;
      const token = ++this.imageToken;
      this.mesh = assemble(model);
      this.options.selected = null;
      this.options.hidden = [];
      this.hidden.clear();
      this.updateRanges();
      if (this.gl.isContextLost()) return;
      const gl=this.gl;
      gl.bindBuffer(gl.ARRAY_BUFFER,this.buffer);
      gl.bufferData(gl.ARRAY_BUFFER,this.mesh.vertices,gl.STATIC_DRAW);
      const image = new Image();
      this.readyTexture=false;
      image.onload = () => {
        if (this.disposed || token!==this.imageToken || gl.isContextLost()) return;
        try {
          gl.bindTexture(gl.TEXTURE_2D,this.atlas);
          gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
          gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
          this.textureSize=[image.naturalWidth,image.naturalHeight];
          this.readyTexture=true;
        } catch (err) {
          this.events.onError?.(err.message);
        }
        this.invalidate();
      };
      image.onerror = () => {
        if (!this.disposed && token===this.imageToken) this.events.onError?.('No se ha podido leer la textura del modelo.');
      };
      image.src=model.texture;
      this.invalidate();
    }

    setOptions(options={}) {
      this.options={...this.options,...options};
      if (Object.hasOwn(options,'hidden')) {
        this.hidden=new Set(options.hidden || []);
        this.updateRanges();
      }
      this.invalidate();
    }

    updateRanges() {
      this.ranges=[];
      if (!this.mesh) return;
      this.mesh.ranges.forEach(([first,count],i) => {
        if (!count || this.hidden.has(i)) return;
        const previous=this.ranges[this.ranges.length-1];
        if (previous && previous[0]+previous[1]===first) previous[1]+=count;
        else this.ranges.push([first,count]);
      });
    }

    getCamera() { return {...this.camera}; }
    setCamera(change={}) {
      for (const k of Object.keys(HOME)) {
        if (Number.isFinite(change[k])) this.camera[k]=change[k];
      }
      this.camera.yaw=((this.camera.yaw+180)%360+360)%360-180;
      this.camera.pitch=clamp(this.camera.pitch,-89.5,89.5);
      this.camera.zoom=clamp(this.camera.zoom,0.3,8);
      this.camera.panX=clamp(this.camera.panX,-3,3);
      this.camera.panY=clamp(this.camera.panY,-3,3);
      this.invalidate();
    }

    move(change) {
      this.setCamera(change);
      this.events.onCameraChange?.(this.getCamera());
    }
    view(name) {
      const pair=VIEWS[name];
      if (pair) this.move({yaw:pair[0],pitch:pair[1],panX:0,panY:0});
    }
    zoomBy(factor) {
      if (factor>0) this.move({zoom:this.camera.zoom*factor});
    }
    reset() { this.move(HOME); }

    invalidate() {
      if (this.disposed || this.frame!==null || this.gl.isContextLost()) return;
      this.frame=requestAnimationFrame(() => {
        this.frame=null;
        this.draw();
      });
    }

    resize() {
      const rect=this.canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return null;
      const ratio=Math.min(window.devicePixelRatio||1,2);
      const width=Math.max(1,Math.round(rect.width*ratio));
      const height=Math.max(1,Math.round(rect.height*ratio));
      if (this.canvas.width!==width || this.canvas.height!==height) {
        this.canvas.width=width;
        this.canvas.height=height;
      }
      return rect;
    }

    draw(point=null) {
      const rect=this.resize();
      if (!rect || this.disposed || this.gl.isContextLost()) return null;
      const gl=this.gl,w=gl.drawingBufferWidth,h=gl.drawingBufferHeight;
      gl.bindFramebuffer(gl.FRAMEBUFFER,point ? this.pickFbo : null);
      let left=0,bottom=0;
      if (point) {
        left=-clamp(Math.floor((point.x-rect.left)/rect.width*w),0,w-1);
        bottom=-(h-1-clamp(Math.floor((point.y-rect.top)/rect.height*h),0,h-1));
      }
      gl.viewport(left,bottom,w,h);
      gl.disable(gl.DITHER);
      gl.disable(gl.BLEND);
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.clearColor(0,0,0,0);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      if (!this.mesh) {
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        return null;
      }
      const {yaw,pitch,zoom,panX,panY}=this.camera;
      const a=yaw*RADIANS,b=pitch*RADIANS,sy=Math.sin(a),cy=Math.cos(a),sp=Math.sin(b),cp=Math.cos(b);
      const half=Math.max(this.mesh.halfHeight, this.mesh.radius*.72, this.mesh.horizontalRadius*h/w,0.1);
      const pixels=h/(2*half*1.16)*zoom;
      gl.useProgram(this.program);
      gl.bindBuffer(gl.ARRAY_BUFFER,this.buffer);
      for (const [loc,size,offset] of this.attributes) {
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc,size,gl.FLOAT,false,FLOATS_PER_VERTEX*4,offset);
      }
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D,this.atlas);
      const u=this.uniforms;
      gl.uniform1i(u.Atlas,0);
      gl.uniform2fv(u.TextureSize,this.textureSize);
      gl.uniform3f(u.Right,cy,0,sy);
      gl.uniform3f(u.Up,-sy*sp,cp,cy*sp);
      gl.uniform3f(u.Front,sy*cp,sp,-cy*cp);
      gl.uniform3fv(u.Center,this.mesh.center);
      gl.uniform2f(u.HalfViewport,w/2,h/2);
      gl.uniform2f(u.Pan,panX,panY);
      gl.uniform1f(u.Pixels,pixels);
      gl.uniform1f(u.Depth,Math.max(this.mesh.radius*1.05,1));
      gl.uniform1f(u.Stroke,Math.max(1,w/rect.width));
      gl.uniform1f(u.Selected,this.options.selected===null ? -1 : this.options.selected+1);
      gl.uniform1i(u.Clay,this.options.clay||!this.readyTexture);
      gl.uniform1i(u.Edges,!!this.options.edges);
      gl.uniform1i(u.Pick,!!point);
      for (const [first,count] of this.ranges) gl.drawArrays(gl.TRIANGLES,first,count);
      if (!point) return null;
      const pixel=new Uint8Array(4);
      gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      gl.viewport(0,0,w,h);
      const id=pixel[0]+pixel[1]*256+pixel[2]*65536;
      return id ? id-1 : null;
    }

    bindInput() {
      const canvas=this.canvas;
      const listen=(name,fn,options={}) => canvas.addEventListener(name,fn,{...options,signal:this.listeners.signal});
      listen('contextmenu',e=>e.preventDefault());
      listen('pointerdown',e=>{
        if (e.button>2 || this.pointers.size>=2) return;
        canvas.focus({preventScroll:true});
        canvas.setPointerCapture(e.pointerId);
        this.pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,sx:e.clientX,sy:e.clientY,
          moved:false,pan:e.shiftKey||e.button===1||e.button===2});
        canvas.style.cursor='grabbing';
        if (this.pointers.size===2) {
          for (const p of this.pointers.values()) p.moved=true;
        }
      });
      listen('pointermove',e=>{
        const p=this.pointers.get(e.pointerId);
        if (!p) return;
        let dx=e.clientX-p.x,dy=e.clientY-p.y;
        const rect=canvas.getBoundingClientRect();
        if (!p.moved && Math.hypot(e.clientX-p.sx,e.clientY-p.sy)<4) return;
        p.moved=true;
        if (this.pointers.size===2) {
          const other=[...this.pointers.values()].find(q=>q!==p);
          const oldDistance=Math.hypot(other.x-p.x,other.y-p.y);
          const distance=Math.hypot(other.x-e.clientX,other.y-e.clientY);
          const change={panX:this.camera.panX+dx/rect.width,panY:this.camera.panY-dy/rect.height};
          if (oldDistance>4 && distance>4) change.zoom=this.camera.zoom*distance/oldDistance;
          this.move(change);
        } else if (p.pan || e.shiftKey) {
          this.move({panX:this.camera.panX+2*dx/rect.width,panY:this.camera.panY-2*dy/rect.height});
        } else {
          this.move({yaw:this.camera.yaw-dx*.43,pitch:this.camera.pitch+dy*.43});
        }
        p.x=e.clientX; p.y=e.clientY;
      });
      const release=(e, allowPick)=>{
        const p=this.pointers.get(e.pointerId);
        if (!p) return;
        this.pointers.delete(e.pointerId);
        if (!this.pointers.size) canvas.style.cursor='grab';
        if (allowPick && !p.moved && !p.pan &&
            Math.hypot(e.clientX-p.sx,e.clientY-p.sy)<4) {
          this.events.onPick?.(this.draw({x:e.clientX,y:e.clientY}));
        }
      };
      listen('pointerup',e=>release(e,true));
      listen('pointercancel',e=>release(e,false));
      listen('lostpointercapture',e=>release(e,false));
      listen('wheel',e=>{
        e.preventDefault();
        const pixels=e.deltaY*(e.deltaMode===1 ? 16 : e.deltaMode===2 ? canvas.clientHeight : 1);
        this.zoomBy(Math.exp(-clamp(pixels,-400,400)*.0017));
      },{passive:false});
      listen('keydown',e=>{
        const c=this.camera, step=e.shiftKey ? 15 : 5;
        switch(e.key) {
          case 'ArrowLeft': this.move({yaw:c.yaw-step}); break;
          case 'ArrowRight': this.move({yaw:c.yaw+step}); break;
          case 'ArrowUp': this.move({pitch:c.pitch+step}); break;
          case 'ArrowDown': this.move({pitch:c.pitch-step}); break;
          case '+': case '=': this.zoomBy(1.2); break;
          case '-': this.zoomBy(1/1.2); break;
          case 'Home': this.reset(); break;
          default: return;
        }
        e.preventDefault();
      });
      listen('webglcontextlost',e=>{
        e.preventDefault();
        if (this.frame!==null) cancelAnimationFrame(this.frame);
        this.frame=null;
      });
      listen('webglcontextrestored',()=>{
        try {
          this.initGraphics();
          const options={...this.options,hidden:[...this.hidden]};
          if (this.model) this.setModel(this.model);
          this.setOptions(options);
        } catch (err) { this.events.onError?.(err.message); }
      });
    }

    dispose() {
      this.disposed=true;
      this.imageToken++;
      if (this.frame!==null) cancelAnimationFrame(this.frame);
      this.listeners.abort();
      this.resizeObserver.disconnect();
      const gl=this.gl;
      gl.deleteBuffer(this.buffer);
      gl.deleteTexture(this.atlas);
      gl.deleteTexture(this.pickColor);
      gl.deleteRenderbuffer(this.pickDepth);
      gl.deleteFramebuffer(this.pickFbo);
      gl.deleteProgram(this.program);
      this.mesh=null;
      this.model=null;
    }
  }
  window.HeadRenderer=HeadRenderer;
})();
