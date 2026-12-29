import { createWorker } from '../../cloudflare/worker.js';

export { VoicesRoom } from './room.js';
export default createWorker({ apps: { voices: 'VOICES_ROOM' }, home: 'voices' });
