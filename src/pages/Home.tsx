import GenerateForm from "../components/GenerateForm";

interface Props {
  isReady: boolean;
}

export default function HomePage({ isReady }: Props) {
  return <GenerateForm isReady={isReady} />;
}
