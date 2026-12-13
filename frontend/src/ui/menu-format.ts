import { text } from './strings';

/**
 * O tempo jogado como gente lê: "menos de um minuto", "12 min", "2 h 05 min". Sem segundos: na
 * pausa e no fim do capítulo o que importa é a ordem de grandeza, e um relógio correndo distrai.
 */
export function formatPlayTime(seconds: number): string {
  const t = text.time;
  const total = Number.isFinite(seconds) ? Math.max(0, Math.floor(seconds / 60)) : 0;
  if (total < 1) return t.underMinute;
  const hours = Math.floor(total / 60);
  const minutes = total % 60;
  if (hours === 0) return `${minutes} ${t.minutes}`;
  return `${hours} ${t.hours} ${String(minutes).padStart(2, '0')} ${t.minutes}`;
}

/** Nome do arquivo do save exportado, com a data do dia (o jogador guarda mais de um sem sobrescrever). */
export function saveFileName(date: Date): string {
  const pad = (n: number): string => String(n).padStart(2, '0');
  return `minasoko-save-${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}.json`;
}
