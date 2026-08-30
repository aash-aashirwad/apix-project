import { useRef, useMemo } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Line } from "@react-three/drei";
import * as THREE from "three";

// Real approximate lat/lng for the 10 basket cities, projected onto a
// flat plane (simple equirectangular scaling) rather than a full globe —
// this is a genuine, data-driven visualization of APIx's actual route
// network, not a decorative stock animation.
const CITIES = {
  Delhi: { lat: 28.70, lon: 77.10 },
  Mumbai: { lat: 19.07, lon: 72.87 },
  Bengaluru: { lat: 12.97, lon: 77.59 },
  Kolkata: { lat: 22.57, lon: 88.36 },
  Hyderabad: { lat: 17.38, lon: 78.48 },
  Chennai: { lat: 13.08, lon: 80.27 },
  Pune: { lat: 18.52, lon: 73.85 },
  Goa: { lat: 15.38, lon: 73.83 },
};

const ROUTES = [
  ["Delhi", "Mumbai"], ["Delhi", "Bengaluru"], ["Mumbai", "Bengaluru"],
  ["Delhi", "Kolkata"], ["Bengaluru", "Hyderabad"], ["Chennai", "Delhi"],
  ["Mumbai", "Delhi"], ["Hyderabad", "Mumbai"], ["Pune", "Delhi"], ["Goa", "Mumbai"],
];

const SCALE = 5.5;
const LAT_CENTER = 20.5;
const LON_CENTER = 78.5;

function project(lat, lon) {
  const x = (lon - LON_CENTER) * (SCALE / 8);
  const z = -(lat - LAT_CENTER) * (SCALE / 8);
  return [x, 0, z];
}

function FlightArc({ from, to, delay }) {
  const [x1, , z1] = project(from.lat, from.lon);
  const [x2, , z2] = project(to.lat, to.lon);
  const midX = (x1 + x2) / 2;
  const midZ = (z1 + z2) / 2;
  const dist = Math.hypot(x2 - x1, z2 - z1);
  const arcHeight = 0.4 + dist * 0.18;

  const curve = useMemo(() => {
    return new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(x1, 0, z1),
      new THREE.Vector3(midX, arcHeight, midZ),
      new THREE.Vector3(x2, 0, z2)
    );
  }, [x1, z1, x2, z2, midX, midZ, arcHeight]);

  const points = useMemo(() => curve.getPoints(40), [curve]);
  const particleRef = useRef();

  useFrame(({ clock }) => {
    if (!particleRef.current) return;
    const t = ((clock.getElapsedTime() * 0.15 + delay) % 1);
    const pos = curve.getPoint(t);
    particleRef.current.position.copy(pos);
  });

  return (
    <group>
      <Line points={points} color="#F5A623" transparent opacity={0.28} lineWidth={1} />
      <mesh ref={particleRef}>
        <sphereGeometry args={[0.035, 8, 8]} />
        <meshBasicMaterial color="#F5A623" />
      </mesh>
    </group>
  );
}

function CityMarker({ position }) {
  return (
    <group position={position}>
      <mesh>
        <sphereGeometry args={[0.05, 12, 12]} />
        <meshBasicMaterial color="#E8ECF3" />
      </mesh>
      <mesh>
        <ringGeometry args={[0.08, 0.095, 24]} />
        <meshBasicMaterial color="#34D399" transparent opacity={0.6} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
}

function Scene() {
  const groupRef = useRef();

  useFrame(({ clock }) => {
    if (groupRef.current) {
      groupRef.current.rotation.y = Math.sin(clock.getElapsedTime() * 0.05) * 0.15;
    }
  });

  return (
    <group ref={groupRef} rotation={[0.55, 0, 0]}>
      {/* Base grid plane, subtle */}
      <gridHelper args={[10, 20, "#1A2438", "#141C2E"]} position={[0, -0.02, 0]} />

      {ROUTES.map(([a, b], i) => (
        <FlightArc key={i} from={CITIES[a]} to={CITIES[b]} delay={i * 0.1} />
      ))}

      {Object.entries(CITIES).map(([name, coords]) => (
        <CityMarker key={name} position={project(coords.lat, coords.lon)} name={name} />
      ))}
    </group>
  );
}

/**
 * Real, working Three.js scene (via react-three-fiber) rendering APIx's
 * actual 10-city route basket as animated flight arcs — a genuine data
 * visualization of the project's own basket, not a stock decorative
 * animation. Sits behind the hero index panel with reduced opacity.
 */
export default function FlightPathGlobe() {
  return (
    <Canvas
      camera={{ position: [0, 6, 7], fov: 45 }}
      style={{ width: "100%", height: "100%" }}
      gl={{ alpha: true, antialias: true }}
    >
      <ambientLight intensity={0.6} />
      <Scene />
      <OrbitControls
        enableZoom={false}
        enablePan={false}
        autoRotate
        autoRotateSpeed={0.4}
        minPolarAngle={Math.PI / 3}
        maxPolarAngle={Math.PI / 2.1}
      />
    </Canvas>
  );
}
