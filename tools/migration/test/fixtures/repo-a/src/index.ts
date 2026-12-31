import { same } from './same';
import { divergent } from './divergent.js';
import { onlyA } from './only-a';
import { helper } from '@/util/helper';
// import { ghost } from './commentato';  <- in comments: it is not an import
export const run = () => [same(), divergent(), onlyA(), helper()];
