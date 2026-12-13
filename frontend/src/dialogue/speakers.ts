/**
 * Quem pode aparecer numa conversa: o nome na plaquinha, o kanji do selo e a voz do texto
 * (dialogue/talk-voice.ts). Os aldeões sem nome não entram aqui: eles não falam.
 */
export type SpeakerId = 'nagi' | 'mogu' | 'tsubame';

/**
 * A voz das letras: `blip` é um toque curto a cada poucas letras (`pitch` em Hz, `wave` o timbre);
 * `mogu` não tem letras, só o som dele no começo da fala.
 */
export type TalkVoiceSpec = { kind: 'blip'; pitch: number; wave: OscillatorType; wood: boolean } | { kind: 'mogu' };

export interface Speaker {
  name: string;
  kanji: string;
  voice: TalkVoiceSpec;
  /** A forma da silhueta provisória, enquanto o retrato não existe. */
  shape: 'person' | 'kappa';
}

export const SPEAKERS: Record<SpeakerId, Speaker> = {
  // Toque seco de madeira, médio: a voz dela é firme e curta
  nagi: { name: 'Nagi', kanji: '凪', voice: { kind: 'blip', pitch: 620, wave: 'triangle', wood: true }, shape: 'person' },
  mogu: { name: 'Mogu', kanji: '河', voice: { kind: 'mogu' }, shape: 'kappa' },
  // Mais alta e ligeira: ela corre pelos telhados e fala depressa
  tsubame: { name: 'Tsubame', kanji: '燕', voice: { kind: 'blip', pitch: 980, wave: 'sine', wood: false }, shape: 'person' },
};
