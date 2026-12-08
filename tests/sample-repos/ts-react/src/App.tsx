import { Button } from './components/Button';
import { formatPrice } from './utils/format';

export function App() {
  return <Button label={formatPrice(12.5)} onClick={() => undefined} />;
}
