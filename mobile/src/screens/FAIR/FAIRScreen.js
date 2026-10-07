import AIDraftBanner from '../../components/AIDraftBanner';
import AppCard from '../../components/AppCard';
import InfoRow from '../../components/InfoRow';
import LinkedIssueCard from '../../components/LinkedIssueCard';
import ReportSection from '../../components/ReportSection';
import ScreenContainer from '../../components/ScreenContainer';
import SectionHeader from '../../components/SectionHeader';
import StatusBadge from '../../components/StatusBadge';
import { useLinkedIssue } from '../../hooks/useLinkedIssue';

export default function FAIRScreen({ route }) {
  const linked = useLinkedIssue(route.params?.issueId);
  const issue = linked.issue;

  return (
    <ScreenContainer>
      <AIDraftBanner
        title="First Article Inspection Report"
        subtitle="AI-generated FAIR content arrives in Phase 5."
      />
      <LinkedIssueCard linked={linked} />

      <SectionHeader title="Part Information" style={{ marginTop: 0 }} />
      <AppCard>
        <InfoRow label="Part Number" value={issue?.partNumber} />
        <InfoRow label="Part Name" value={issue?.partName} />
        <InfoRow label="Supplier" value={issue?.supplierName} last />
      </AppCard>

      <SectionHeader title="Drawing Information" />
      <AppCard>
        <InfoRow label="Drawing Number" value={issue?.drawingNumber} last />
      </AppCard>

      <SectionHeader title="Material" />
      <AppCard>
        <InfoRow label="Material" value={issue?.material} last />
      </AppCard>

      <SectionHeader title="Inspection Data" />
      <ReportSection title="Dimensions" />
      <ReportSection title="Specifications" />
      <ReportSection title="Inspection Results" />
      <ReportSection title="Measurements" />
      <ReportSection title="Results" />

      <SectionHeader title="Approval" />
      <AppCard>
        <InfoRow label="Approval Status">
          <StatusBadge label="Not submitted" tone="neutral" />
        </InfoRow>
        <InfoRow label="Approved By" value="—" last />
      </AppCard>
    </ScreenContainer>
  );
}
