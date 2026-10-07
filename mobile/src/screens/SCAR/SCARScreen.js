import AIDraftBanner from '../../components/AIDraftBanner';
import AppCard from '../../components/AppCard';
import InfoRow from '../../components/InfoRow';
import LinkedIssueCard from '../../components/LinkedIssueCard';
import ReportSection from '../../components/ReportSection';
import ScreenContainer from '../../components/ScreenContainer';
import StatusBadge from '../../components/StatusBadge';
import { spacing } from '../../constants/layout';
import { useLinkedIssue } from '../../hooks/useLinkedIssue';

export default function SCARScreen({ route }) {
  const linked = useLinkedIssue(route.params?.issueId);
  const issue = linked.issue;

  return (
    <ScreenContainer>
      <AIDraftBanner title="Supplier Corrective Action Request" />
      <LinkedIssueCard linked={linked} />

      <ReportSection
        title="Issue"
        content={
          issue
            ? `${issue.issueNumber} — ${issue.defectType} (${issue.partNumber}, ${issue.supplierName})`
            : undefined
        }
        pendingText="Select a quality issue to link this SCAR."
      />
      <ReportSection
        title="Problem Description"
        content={issue?.description}
        pendingText="Linked from the quality issue once selected."
      />
      <ReportSection title="Containment Action" />
      <ReportSection title="Root Cause" />
      <ReportSection title="Corrective Action" />
      <ReportSection title="Preventive Action" />
      <ReportSection title="Verification" />

      <AppCard style={{ marginTop: spacing.xs }}>
        <InfoRow label="Report Status" last>
          <StatusBadge label="Not generated" tone="neutral" />
        </InfoRow>
      </AppCard>
    </ScreenContainer>
  );
}
