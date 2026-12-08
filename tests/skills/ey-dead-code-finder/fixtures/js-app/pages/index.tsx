import Card from '@/components/Card';
import { names } from '../src/registry';

export const getStaticProps = async () => ({ props: { names } });
export const helperForPage = 1;
export default function Home() {
  return <Card title="home" />;
}
