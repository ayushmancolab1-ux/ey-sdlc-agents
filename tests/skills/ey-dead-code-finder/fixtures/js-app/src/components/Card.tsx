import React from 'react';
import { useMemo } from 'react';
import type { Props } from './types';
import { fmt } from '../format';

export default function Card(p: Props) {
  return <div>{fmt(p.title)}</div>;
}
