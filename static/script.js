nime({
  targets: '#start-btn',
  translateY: [-100, 0],
  opacity: [0, 1],
  duration: 1500,
  easing: 'easeOutElastic(1, .8)'
});

// ✅ 2. Three.js — Simple 3D cube background
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(
  75,
  window.innerWidth / window.innerHeight,
  0.1,
  1000
);
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('arena') });
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);

// Background image
const bgTexture = new THREE.TextureLoader().load('/static/backgrdcity.png');
scene.background = bgTexture;

// Cube
const geometry = new THREE.BoxGeometry();
const material = new THREE.MeshStandardMaterial({ color: 0x33ccff });
const cube = new THREE.Mesh(geometry, material);
scene.add(cube);

// Lighting
const light = new THREE.PointLight(0xffffff, 1, 100);
light.position.set(5, 5, 5);
scene.add(light);

camera.position.z = 3;

function animate() {
  requestAnimationFrame(animate);
  cube.rotation.x += 0.01;
  cube.rotation.y += 0.02;
  renderer.render(scene, camera);
}
animate();

// ✅ 3. Howler.js — Background or button sound
const sound = new Howl({
  src: ["/static/app enter.mp3"],
  volume: 0.7
});

document.getElementById("start-btn").addEventListener("click", () => {
  sound.play();
});