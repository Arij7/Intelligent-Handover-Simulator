import HandoverAnalysis from '../components/HandoverAnalysis';
import { useAnalysis } from '../hooks/useAnalysis';

export default function HandoverAnalysisPage({ simulation }) {
  const { analysis, loading, error, errorHint, refresh } = useAnalysis(simulation.params);

  return (
    <div className="page">
      <HandoverAnalysis analysis={analysis} loading={loading} error={error} errorHint={errorHint} onRefresh={refresh} />
    </div>
  );
}
