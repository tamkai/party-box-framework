// three.js から使うものだけを取り出して kit/3d/three.js を作るための入口。
// 部品を足すときと、作り直すとき: kit/README.md の「three.js を更新する」を参照。
export {
  ACESFilmicToneMapping, AdditiveBlending, BoxGeometry, BufferAttribute, BufferGeometry,
  CapsuleGeometry, CatmullRomCurve3, CircleGeometry, Color, CylinderGeometry, DoubleSide,
  DynamicDrawUsage, EdgesGeometry, FogExp2, Group, HalfFloatType, LatheGeometry, LineBasicMaterial,
  LineSegments, MathUtils, Mesh, MeshBasicMaterial, PerspectiveCamera, PlaneGeometry, Points,
  RingGeometry, Scene, ShaderMaterial, SphereGeometry, TorusGeometry, TubeGeometry, Vector2, Vector3,
  WebGLRenderer, WebGLRenderTarget,
} from 'three';
export {
  BackSide, CanvasTexture, ConeGeometry, DirectionalLight, HemisphereLight, MeshStandardMaterial,
  NeutralToneMapping, PCFShadowMap, PMREMGenerator, PointLight, RepeatWrapping, SRGBColorSpace,
} from 'three';
export { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
export { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
export { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
export { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
export { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
export { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
