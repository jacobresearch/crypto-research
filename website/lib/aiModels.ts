/** One model from Epoch AI. Fields Epoch has no figure for are left out. */
export type AiModel = {
  name: string;
  org: string;
  developer: string;
  date: string;
  /** Training compute in FLOP. */
  compute: number;
  confidence?: string;
  parameters?: number;
  /** Compute cost of the training run, in 2023 US dollars. */
  cost?: number;
  dataset?: number;
  /** Dataset size counts tokens. Otherwise images, videos and so on. */
  tokens?: boolean;
  hours?: number;
  /** Among the five largest training runs when released. */
  frontier?: boolean;
};

export type AiModelData = {
  models: AiModel[];
  recent_total: number;
  recent_with_compute: number;
};

/** Tokens trained on for each parameter. Only for models whose dataset counts tokens. */
export const tokensPerParameter = (m: AiModel) =>
  m.tokens && m.dataset && m.parameters ? m.dataset / m.parameters : undefined;
