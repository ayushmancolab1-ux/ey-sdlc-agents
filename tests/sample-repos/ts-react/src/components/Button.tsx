type Props = { label: string; onClick: () => void };

// STORY-7: accessible primary button
export function Button({ label, onClick }: Props) {
  return (
    <button type="button" onClick={onClick}>
      {label}
    </button>
  );
}
