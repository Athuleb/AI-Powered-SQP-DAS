import AIDraftBanner from '../../components/AIDraftBanner';
import LinkedIssueCard from '../../components/LinkedIssueCard';
import ReportSection from '../../components/ReportSection';
import ScreenContainer from '../../components/ScreenContainer';
import { useLinkedIssue } from '../../hooks/useLinkedIssue';

const STEPS = [
  { code: 'D1', title: 'Team' },
  { code: 'D2', title: 'Problem Description' },
  { code: 'D3', title: 'Interim Containment' },
  { code: 'D4', title: 'Root Cause Analysis' },
  { code: 'D5', title: 'Permanent Corrective Action' },
  { code: 'D6', title: 'Implementation' },
  { code: 'D7', title: 'Prevent Recurrence' },
  { code: 'D8', title: 'Closure' },
];

export default function EightDScreen({ route }) {
  const linked = useLinkedIssue(route.params?.issueId);
  const issue = linked.issue;

  const contentFor = (code) => {
    if (!issue) return undefined;
    if (code === 'D1') return `Quality Engineer: ${issue.assignedEngineerName ?? 'Unassigned'}`;
    if (code === 'D2') return issue.description;
    return undefined;
  };

  return (
    <ScreenContainer>
      <AIDraftBanner title="8D Problem-Solving Report" />
      <LinkedIssueCard linked={linked} />
      {STEPS.map((step) => (
        <ReportSection
          key={step.code}
          code={step.code}
          title={step.title}
          content={contentFor(step.code)}
        />
      ))}
    </ScreenContainer>
  );
}
