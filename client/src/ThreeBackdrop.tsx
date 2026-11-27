import { useEffect, useRef } from 'react';
import * as THREE from 'three';

/**
 * Interactive 3D WebGL ambient backdrop powered by Three.js.
 * Styled in Keystone International School's official palette:
 * - Keystone Deep Crimson (#9d0a28)
 * - IGBC Platinum Eco-Green (#39641d)
 * - Idea Loom Innovation Amber/Terracotta (#ea6020)
 */
export function ThreeBackdrop() {
  const hostRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = hostRef.current;
    if (!container) return;

    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    } catch {
      return;
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setClearColor(0x000000, 0);
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 100);
    camera.position.set(0, 0, 14);

    const ambient = new THREE.AmbientLight(0xffffff, 0.92);
    scene.add(ambient);

    const dirLight1 = new THREE.DirectionalLight(0xfff5f7, 1.15);
    dirLight1.position.set(8, 10, 10);
    scene.add(dirLight1);

    const dirLight2 = new THREE.DirectionalLight(0xf3f8f0, 0.88);
    dirLight2.position.set(-10, -6, 8);
    scene.add(dirLight2);

    const rootGroup = new THREE.Group();
    scene.add(rootGroup);

    // 1. Three Keystone Brand 3D Ribbon Waves (Crimson #9d0a28, IGBC Eco-Green #39641d, Idea Loom #ea6020)
    const ribbonConfigs = [
      { color: 0x9d0a28, yOffset: 3.1, zOffset: -3.2, amp: 0.72, freq: 0.32, phase: 0 },
      { color: 0x39641d, yOffset: 0.0, zOffset: -4.4, amp: 0.85, freq: 0.27, phase: 1.8 },
      { color: 0xea6020, yOffset: -3.2, zOffset: -3.6, amp: 0.68, freq: 0.35, phase: 3.4 },
    ];

    const ribbonEntries: Array<{
      mesh: THREE.Mesh;
      cfg: (typeof ribbonConfigs)[number];
    }> = [];

    for (const cfg of ribbonConfigs) {
      const pts: THREE.Vector3[] = [];
      const segments = 28;
      for (let i = 0; i <= segments; i++) {
        const t = i / segments;
        const x = (t - 0.5) * 28;
        const y = cfg.yOffset + Math.sin(x * cfg.freq + cfg.phase) * cfg.amp;
        const z = cfg.zOffset + Math.cos(x * 0.22 + cfg.phase) * 0.9;
        pts.push(new THREE.Vector3(x, y, z));
      }
      const curve = new THREE.CatmullRomCurve3(pts);
      const geom = new THREE.TubeGeometry(curve, 72, 0.085, 10, false);
      const mat = new THREE.MeshStandardMaterial({
        color: cfg.color,
        roughness: 0.35,
        metalness: 0.2,
        transparent: true,
        opacity: 0.22,
      });
      const mesh = new THREE.Mesh(geom, mat);
      rootGroup.add(mesh);
      ribbonEntries.push({ mesh, cfg });
    }

    // 2. Floating 3D Geometric Crystals & Rings around perimeter
    const shapeSpecs = [
      { type: 'ico', pos: [-9.2, 3.8, -2.5], scale: 1.05, color: 0x9d0a28, speed: 0.32 },
      { type: 'torus', pos: [9.6, 3.5, -3.2], scale: 0.95, color: 0x39641d, speed: 0.28 },
      { type: 'octa', pos: [-9.8, -3.4, -2.2], scale: 0.9, color: 0xea6020, speed: 0.36 },
      { type: 'ico', pos: [9.4, -3.6, -2.8], scale: 1.1, color: 0x9d0a28, speed: 0.26 },
      { type: 'torus', pos: [-6.5, 4.9, -4.8], scale: 0.72, color: 0xea6020, speed: 0.42 },
      { type: 'octa', pos: [6.8, -4.8, -4.5], scale: 0.78, color: 0x39641d, speed: 0.38 },
    ];

    const floatingMeshes: Array<{
      mesh: THREE.Mesh;
      baseY: number;
      speed: number;
      phase: number;
    }> = [];

    shapeSpecs.forEach((spec, idx) => {
      let geom: THREE.BufferGeometry;
      if (spec.type === 'torus') {
        geom = new THREE.TorusGeometry(0.75, 0.16, 16, 42);
      } else if (spec.type === 'octa') {
        geom = new THREE.OctahedronGeometry(0.72, 0);
      } else {
        geom = new THREE.IcosahedronGeometry(0.76, 0);
      }

      const mat = new THREE.MeshStandardMaterial({
        color: spec.color,
        roughness: 0.25,
        metalness: 0.25,
        transparent: true,
        opacity: 0.22,
        wireframe: idx % 2 === 1,
      });

      const mesh = new THREE.Mesh(geom, mat);
      mesh.position.set(spec.pos[0], spec.pos[1], spec.pos[2]);
      mesh.scale.setScalar(spec.scale);
      rootGroup.add(mesh);
      floatingMeshes.push({ mesh, baseY: spec.pos[1], speed: spec.speed, phase: idx * 1.15 });
    });

    // 3. Soft 3D Particle Field
    const particleCount = 110;
    const positions = new Float32Array(particleCount * 3);
    const colors = new Float32Array(particleCount * 3);
    const palette = [new THREE.Color(0x9d0a28), new THREE.Color(0x39641d), new THREE.Color(0xea6020)];

    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 28;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 16;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 10 - 3;
      const c = palette[i % palette.length];
      colors[i * 3] = c.r;
      colors[i * 3 + 1] = c.g;
      colors[i * 3 + 2] = c.b;
    }

    const pGeom = new THREE.BufferGeometry();
    pGeom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    pGeom.setAttribute('color', new THREE.BufferAttribute(colors, 3));

    const spriteCanvas = document.createElement('canvas');
    spriteCanvas.width = 32;
    spriteCanvas.height = 32;
    const sCtx = spriteCanvas.getContext('2d');
    if (sCtx) {
      const grad = sCtx.createRadialGradient(16, 16, 1, 16, 16, 15);
      grad.addColorStop(0, 'rgba(255,255,255,1)');
      grad.addColorStop(0.5, 'rgba(255,255,255,0.55)');
      grad.addColorStop(1, 'rgba(255,255,255,0)');
      sCtx.fillStyle = grad;
      sCtx.fillRect(0, 0, 32, 32);
    }
    const pTex = new THREE.CanvasTexture(spriteCanvas);

    const pMat = new THREE.PointsMaterial({
      size: 0.24,
      map: pTex,
      vertexColors: true,
      transparent: true,
      opacity: 0.55,
      depthWrite: false,
    });

    const particles = new THREE.Points(pGeom, pMat);
    rootGroup.add(particles);

    const mouse = { x: 0, y: 0, tx: 0, ty: 0 };
    const onPointerMove = (e: PointerEvent) => {
      mouse.tx = (e.clientX / window.innerWidth - 0.5) * 2;
      mouse.ty = (e.clientY / window.innerHeight - 0.5) * 2;
    };
    window.addEventListener('pointermove', onPointerMove, { passive: true });

    const onResize = () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    };
    window.addEventListener('resize', onResize);

    const clock = new THREE.Clock();
    let rafId = 0;

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      mouse.x += (mouse.tx - mouse.x) * 0.045;
      mouse.y += (mouse.ty - mouse.y) * 0.045;

      rootGroup.rotation.y = mouse.x * 0.09 + Math.sin(t * 0.14) * 0.03;
      rootGroup.rotation.x = mouse.y * 0.06 + Math.cos(t * 0.12) * 0.02;

      for (const item of floatingMeshes) {
        item.mesh.rotation.x = t * item.speed * 0.7;
        item.mesh.rotation.y = t * item.speed;
        item.mesh.position.y = item.baseY + Math.sin(t * 0.85 + item.phase) * 0.45;
      }

      for (const r of ribbonEntries) {
        r.mesh.position.y = Math.sin(t * 0.55 + r.cfg.phase) * 0.28;
        r.mesh.rotation.z = Math.sin(t * 0.25 + r.cfg.phase) * 0.035;
      }

      particles.rotation.y = t * 0.028;
      particles.position.y = Math.sin(t * 0.35) * 0.25;

      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('resize', onResize);
      pGeom.dispose();
      pMat.dispose();
      pTex.dispose();
      for (const r of ribbonEntries) {
        r.mesh.geometry.dispose();
        (r.mesh.material as THREE.Material).dispose();
      }
      for (const item of floatingMeshes) {
        item.mesh.geometry.dispose();
        (item.mesh.material as THREE.Material).dispose();
      }
      renderer.dispose();
      if (renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  return <div ref={hostRef} className="three-backdrop" aria-hidden="true" />;
}
