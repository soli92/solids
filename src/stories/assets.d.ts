// Import di asset statici nelle storie (Vite restituisce l URL del file).
declare module "*.svg" {
  const src: string;
  export default src;
}
declare module "*.png" {
  const src: string;
  export default src;
}
