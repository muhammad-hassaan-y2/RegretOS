"use client";

import { useEffect, useRef } from "react";
import * as THREE from "three";

export function HeroScene() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const renderer = new THREE.WebGLRenderer({
      alpha: true,
      antialias: true,
      canvas,
      powerPreference: "high-performance",
    });
    renderer.setClearColor(0x000000, 0);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
    camera.position.set(0, 0.6, 7.4);

    const group = new THREE.Group();
    scene.add(group);

    const ambient = new THREE.AmbientLight(0x7dd3fc, 0.62);
    scene.add(ambient);

    const key = new THREE.PointLight(0x22d3ee, 12, 18);
    key.position.set(3, 4, 5);
    scene.add(key);

    const violet = new THREE.PointLight(0x8b5cf6, 9, 16);
    violet.position.set(-4, -2, 4);
    scene.add(violet);

    const ringMaterial = new THREE.MeshStandardMaterial({
      color: 0x22d3ee,
      emissive: 0x0891b2,
      emissiveIntensity: 0.6,
      metalness: 0.65,
      roughness: 0.18,
      transparent: true,
      opacity: 0.86,
    });

    const coreMaterial = new THREE.MeshStandardMaterial({
      color: 0xe0f2fe,
      emissive: 0x38bdf8,
      emissiveIntensity: 0.42,
      metalness: 0.35,
      roughness: 0.2,
    });

    const torusA = new THREE.Mesh(new THREE.TorusGeometry(1.72, 0.018, 16, 160), ringMaterial);
    const torusB = new THREE.Mesh(new THREE.TorusGeometry(2.24, 0.012, 16, 160), ringMaterial.clone());
    const torusC = new THREE.Mesh(new THREE.TorusGeometry(2.78, 0.008, 12, 180), ringMaterial.clone());
    torusB.rotation.x = Math.PI / 2.5;
    torusC.rotation.y = Math.PI / 2.8;
    group.add(torusA, torusB, torusC);

    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.72, 2), coreMaterial);
    group.add(core);

    const nodeMaterial = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      emissive: 0x22d3ee,
      emissiveIntensity: 0.95,
      metalness: 0.2,
      roughness: 0.18,
    });

    const nodes: THREE.Mesh[] = [];
    for (let i = 0; i < 16; i += 1) {
      const radius = i % 3 === 0 ? 2.78 : i % 2 === 0 ? 2.24 : 1.72;
      const angle = (i / 16) * Math.PI * 2;
      const node = new THREE.Mesh(new THREE.SphereGeometry(i % 3 === 0 ? 0.045 : 0.06, 18, 18), nodeMaterial);
      node.position.set(Math.cos(angle) * radius, Math.sin(angle) * radius * 0.34, Math.sin(angle) * 0.48);
      group.add(node);
      nodes.push(node);
    }

    const starGeometry = new THREE.BufferGeometry();
    const starCount = 140;
    const positions = new Float32Array(starCount * 3);
    for (let i = 0; i < starCount; i += 1) {
      positions[i * 3] = (Math.random() - 0.5) * 10;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 6.5;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 4 - 2;
    }
    starGeometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const stars = new THREE.Points(
      starGeometry,
      new THREE.PointsMaterial({
        color: 0x93c5fd,
        size: 0.018,
        transparent: true,
        opacity: 0.78,
      }),
    );
    scene.add(stars);

    const resize = () => {
      const parent = canvas.parentElement;
      const width = parent?.clientWidth || 760;
      const height = parent?.clientHeight || 620;
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    };

    resize();
    window.addEventListener("resize", resize);

    let frame = 0;
    let raf = 0;
    const animate = () => {
      frame += 0.01;
      group.rotation.y = frame * 0.26;
      group.rotation.x = Math.sin(frame * 0.55) * 0.08;
      core.rotation.x += 0.004;
      core.rotation.y += 0.006;
      torusA.rotation.z += 0.002;
      torusB.rotation.y -= 0.0016;
      torusC.rotation.x += 0.0013;
      nodes.forEach((node, index) => {
        node.scale.setScalar(0.82 + Math.sin(frame * 2 + index) * 0.16);
      });
      stars.rotation.y -= 0.0008;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(animate);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
      renderer.dispose();
      starGeometry.dispose();
      torusA.geometry.dispose();
      torusB.geometry.dispose();
      torusC.geometry.dispose();
      core.geometry.dispose();
      nodes.forEach((node) => node.geometry.dispose());
    };
  }, []);

  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
      <canvas ref={canvasRef} data-regret-hero-canvas className="h-full w-full" />
    </div>
  );
}
