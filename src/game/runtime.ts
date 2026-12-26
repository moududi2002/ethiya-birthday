import type { Engine } from "./engine/Engine";
import type { Director } from "./story/Director";
/** the one running game, reachable from UI components */
export const rt: { engine: Engine | null; director: Director | null } = { engine: null, director: null };
