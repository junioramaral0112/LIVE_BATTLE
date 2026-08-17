/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base da API (produção). Ex.: https://api.livebattle.com — vazio em dev (proxy Vite). */
  readonly VITE_API_URL?: string;
  /** Base do overlay/WebSocket (produção). Ex.: https://api.livebattle.com — vazio em dev. */
  readonly VITE_OVERLAY_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
