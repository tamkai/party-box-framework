/** 「みんなの声」の部屋。親機が問いを出し、参加者が名前なしで意見を書き、共感を押す。 */
import { BaseRoom, isHost } from '../../cloudflare/room.js';

const MAX_TEXT = 60, MAX_EACH = 5, MAX_VOICES = 300;
const clean = (text, max) => (typeof text === 'string' ? text.trim().slice(0, max) : '');

export class VoicesRoom extends BaseRoom {
  emptyRoom() {
    return { question: '', open: false, voices: [], nextId: 1, usedAt: 0 }; // voices: { id, text, by, likes: [人] }
  }

  /** だれが書いたかは、親機にも見せない。 */
  stateFor(online) {
    const { question, open, voices } = this.room;
    const people = [...online].filter((id) => !isHost(id)).length;
    return (who) => ({
      question, open, people,
      left: MAX_EACH - voices.filter((v) => v.by === who).length,
      voices: voices.map(({ id, text, by, likes }) => ({ id, text, likes: likes.length, mine: by === who, liked: likes.includes(who) })),
    });
  }

  handle(who, type, data) {
    return isHost(who) ? this.lead(type, data) : this.speak(who, type, data);
  }

  lead(type, { question, id }) {
    const { room } = this;
    switch (type) {
      case 'ASK':
        if (!clean(question, MAX_TEXT)) return false;
        Object.assign(room, { question: clean(question, MAX_TEXT), open: true, voices: [] });
        return true;
      case 'OPEN': case 'CLOSE':
        if (!room.question) return false;
        room.open = type === 'OPEN';
        return true;
      case 'REMOVE': {
        const rest = room.voices.filter((v) => v.id !== id);
        if (rest.length === room.voices.length) return false;
        room.voices = rest;
        return true;
      }
    }
    return false;
  }

  speak(who, type, { text, id }) {
    const { room } = this;
    if (!room.open) return false;
    if (type === 'ADD') {
      const words = clean(text, MAX_TEXT);
      if (!words || room.voices.length >= MAX_VOICES || room.voices.filter((v) => v.by === who).length >= MAX_EACH) return false;
      room.voices.push({ id: room.nextId++, text: words, by: who, likes: [] });
      return true;
    }
    const voice = type === 'LIKE' && room.voices.find((v) => v.id === id);
    if (!voice || voice.by === who) return false;
    voice.likes = voice.likes.includes(who) ? voice.likes.filter((p) => p !== who) : [...voice.likes, who];
    return true;
  }
}
