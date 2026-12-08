import { join } from '../util';
const helpers = require('../util/index.ts');
export function get(p: string) { return join(p, helpers.base); }
