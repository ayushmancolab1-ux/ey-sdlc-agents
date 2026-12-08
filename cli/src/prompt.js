import { createInterface } from 'node:readline/promises';

// Interactive only in a TTY without --yes; otherwise return the default answer.
export function interactive(flags) {
  return Boolean(process.stdin.isTTY && process.stdout.isTTY && !flags.yes);
}

export async function ask(flags, question, def = '') {
  if (!interactive(flags)) return def;
  const rl = createInterface({ input: process.stdin, output: process.stdout });
  try {
    const a = (await rl.question(`${question}${def ? ` [${def}]` : ''} `)).trim();
    return a || def;
  } finally {
    rl.close();
  }
}

export async function confirm(flags, question, def = false) {
  const a = await ask(flags, `${question} (y/n)`, def ? 'y' : 'n');
  return /^y(es)?$/i.test(a);
}
