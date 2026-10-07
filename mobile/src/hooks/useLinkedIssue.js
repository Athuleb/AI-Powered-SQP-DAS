import { getQualityIssue } from '../services/dataService';
import { useAsync } from './useAsync';

/** Loads the quality issue a report screen was opened for (`issueId` is optional). */
export function useLinkedIssue(issueId) {
  const { data, loading, error } = useAsync(
    () => (issueId ? getQualityIssue(issueId) : Promise.resolve(null)),
    issueId ?? 'none',
  );
  return { issue: data, loading, error };
}
