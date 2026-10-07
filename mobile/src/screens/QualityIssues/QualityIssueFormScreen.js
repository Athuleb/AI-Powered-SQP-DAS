import { useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppInput from '../../components/AppInput';
import AppText from '../../components/AppText';
import ErrorView from '../../components/ErrorView';
import InfoRow from '../../components/InfoRow';
import LoadingView from '../../components/LoadingView';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import SelectField from '../../components/SelectField';
import { colors } from '../../constants/colors';
import { spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { SEVERITY, toOptions } from '../../constants/status';
import { useAuth } from '../../context/AuthContext';
import { useAsync } from '../../hooks/useAsync';
import { useFormState } from '../../hooks/useFormState';
import {
  createQualityIssue,
  getAssignees,
  getQualityIssue,
  getSuppliers,
  updateQualityIssue,
} from '../../services/dataService';
import { canAssignIssues } from '../../utils/permissions';
import { todayIsoDate, validateIssue } from '../../utils/validators';

const SEVERITY_OPTIONS = toOptions(SEVERITY);

const numberToText = (value) => (value === null || value === undefined ? '' : String(value));

function initialValues(issue) {
  return {
    supplierId: issue?.supplierId ?? null,
    title: issue?.title ?? '',
    description: issue?.description ?? '',
    partNumber: issue?.partNumber ?? '',
    partName: issue?.partName ?? '',
    defectType: issue?.defectType ?? '',
    severity: issue?.severity ?? 'MEDIUM',
    drawingNumber: issue?.drawingNumber ?? '',
    material: issue?.material ?? '',
    quantityInspected: numberToText(issue?.quantityInspected),
    quantityAffected: numberToText(issue?.quantityAffected),
    reportedDate: issue?.reportedDate ?? todayIsoDate(),
    dueDate: issue?.dueDate ?? '',
    assignedEngineerId: 'NONE',
  };
}

/** Creating omits blank optional fields; editing sends `null` for a cleared one. */
function buildPayload(values, isEdit, canAssign) {
  const blank = isEdit ? null : undefined;
  const optionalText = (value) => String(value).trim() || blank;
  const optionalNumber = (value) => (String(value).trim() ? Number(value) : blank);

  const payload = {
    title: values.title.trim(),
    description: values.description.trim(),
    partNumber: values.partNumber.trim(),
    partName: values.partName.trim(),
    defectType: values.defectType.trim(),
    severity: values.severity,
    drawingNumber: optionalText(values.drawingNumber),
    material: optionalText(values.material),
    quantityInspected: optionalNumber(values.quantityInspected),
    quantityAffected: optionalNumber(values.quantityAffected),
    reportedDate: values.reportedDate.trim(),
    dueDate: optionalText(values.dueDate),
  };
  if (!isEdit) {
    payload.supplierId = values.supplierId;
    // Assignment has its own endpoint after creation; on creation only managers may choose.
    if (canAssign && values.assignedEngineerId !== 'NONE') {
      payload.assignedEngineerId = values.assignedEngineerId;
    }
  }
  return payload;
}

function QualityIssueForm({ navigation, issue }) {
  const { user } = useAuth();
  const isEdit = Boolean(issue);
  const canAssign = !isEdit && canAssignIssues(user);
  const { values, errors, setErrors, setField } = useFormState(initialValues(issue));
  const [saving, setSaving] = useState(false);
  const [submitError, setSubmitError] = useState('');

  // Only active suppliers can receive new issues; the supplier is fixed once created.
  const suppliers = useAsync(
    () => (isEdit ? Promise.resolve([]) : getSuppliers({ status: 'ACTIVE' })),
    isEdit ? 'edit' : 'create',
  );
  const assignees = useAsync(
    () => (canAssign ? getAssignees() : Promise.resolve([])),
    canAssign ? 'managers' : 'none',
  );

  const supplierOptions = useMemo(
    () =>
      (suppliers.data ?? []).map((supplier) => ({
        value: supplier.id,
        label: supplier.name,
        description: supplier.supplierCode,
      })),
    [suppliers.data],
  );
  const assigneeOptions = useMemo(
    () => [
      { value: 'NONE', label: 'Unassigned' },
      ...(assignees.data ?? []).map((person) => ({ value: person.id, label: person.fullName })),
    ],
    [assignees.data],
  );

  const submit = async () => {
    const validation = validateIssue(values, { isEdit });
    setErrors(validation);
    setSubmitError('');
    if (Object.keys(validation).length > 0) return;

    setSaving(true);
    try {
      const payload = buildPayload(values, isEdit, canAssign);
      if (isEdit) {
        await updateQualityIssue(issue.id, payload);
        navigation.goBack();
      } else {
        const created = await createQualityIssue(payload);
        navigation.replace(ROUTES.ISSUE_DETAILS, { issueId: created.id });
      }
    } catch (error) {
      setErrors(error.fieldErrors ?? {});
      setSubmitError(error.message);
      setSaving(false);
    }
  };

  return (
    <ScreenContainer keyboardAware>
      {isEdit ? (
        <View style={styles.fixed}>
          <InfoRow label="Issue Number" value={issue.issueNumber} />
          <InfoRow label="Supplier" value={issue.supplierName} last />
        </View>
      ) : (
        <SelectField
          label="Supplier *"
          icon="factory"
          value={values.supplierId}
          options={supplierOptions}
          onChange={setField('supplierId')}
          error={errors.supplierId ?? suppliers.error?.message}
          placeholder={suppliers.loading ? 'Loading suppliers…' : 'Select a supplier'}
          disabled={suppliers.loading}
        />
      )}

      <AppInput
        label="Title *"
        value={values.title}
        onChangeText={setField('title')}
        error={errors.title}
        placeholder="Short summary of the problem"
        maxLength={200}
      />
      <AppInput
        label="Description *"
        value={values.description}
        onChangeText={setField('description')}
        error={errors.description}
        placeholder="What was found, where and how"
        multiline
        maxLength={5000}
      />
      <AppInput
        label="Part Number *"
        value={values.partNumber}
        onChangeText={setField('partNumber')}
        error={errors.partNumber}
        autoCapitalize="characters"
        maxLength={40}
      />
      <AppInput
        label="Part Name *"
        value={values.partName}
        onChangeText={setField('partName')}
        error={errors.partName}
        maxLength={160}
      />
      <AppInput
        label="Defect Type *"
        value={values.defectType}
        onChangeText={setField('defectType')}
        error={errors.defectType}
        placeholder="e.g. Dimensional Deviation"
        maxLength={160}
      />
      <SelectField
        label="Severity *"
        icon="alert-outline"
        value={values.severity}
        options={SEVERITY_OPTIONS}
        onChange={setField('severity')}
        error={errors.severity}
      />
      <AppInput
        label="Drawing Number"
        value={values.drawingNumber}
        onChangeText={setField('drawingNumber')}
        error={errors.drawingNumber}
        maxLength={60}
      />
      <AppInput
        label="Material"
        value={values.material}
        onChangeText={setField('material')}
        error={errors.material}
        maxLength={120}
      />
      <AppInput
        label="Quantity Inspected"
        value={values.quantityInspected}
        onChangeText={setField('quantityInspected')}
        error={errors.quantityInspected}
        keyboardType="number-pad"
      />
      <AppInput
        label="Quantity Affected"
        value={values.quantityAffected}
        onChangeText={setField('quantityAffected')}
        error={errors.quantityAffected}
        keyboardType="number-pad"
      />
      <AppInput
        label="Reported Date *"
        value={values.reportedDate}
        onChangeText={setField('reportedDate')}
        error={errors.reportedDate}
        helper="Format: YYYY-MM-DD"
        placeholder="YYYY-MM-DD"
        autoCapitalize="none"
        autoCorrect={false}
        maxLength={10}
      />
      <AppInput
        label="Due Date"
        value={values.dueDate}
        onChangeText={setField('dueDate')}
        error={errors.dueDate}
        helper="Format: YYYY-MM-DD"
        placeholder="YYYY-MM-DD"
        autoCapitalize="none"
        autoCorrect={false}
        maxLength={10}
      />

      {canAssign ? (
        <SelectField
          label="Assigned Engineer"
          icon="account-outline"
          value={values.assignedEngineerId}
          options={assigneeOptions}
          onChange={setField('assignedEngineerId')}
          error={errors.assignedEngineerId ?? assignees.error?.message}
          disabled={assignees.loading}
        />
      ) : null}
      {!isEdit && !canAssign ? (
        <AppText variant="caption" color={colors.textMuted} style={styles.note}>
          This issue will be assigned to you.
        </AppText>
      ) : null}

      {submitError ? (
        <NoticeBanner
          tone="error"
          icon="alert-circle-outline"
          message={submitError}
          style={styles.banner}
        />
      ) : null}
      <AppButton
        title={isEdit ? 'Save Changes' : 'Create Issue'}
        onPress={submit}
        loading={saving}
      />
      <AppButton
        title="Cancel"
        variant="ghost"
        onPress={() => navigation.goBack()}
        disabled={saving}
        style={styles.cancel}
      />
    </ScreenContainer>
  );
}

export default function QualityIssueFormScreen({ navigation, route }) {
  const issueId = route.params?.issueId;
  const issue = useAsync(
    () => (issueId ? getQualityIssue(issueId) : Promise.resolve(null)),
    issueId ?? 'new',
  );

  if (issue.loading && !issue.data && issueId) return <LoadingView message="Loading issue…" />;
  if (issue.error && issueId) return <ErrorView error={issue.error} onRetry={issue.reload} />;
  return <QualityIssueForm navigation={navigation} issue={issue.data} />;
}

const styles = StyleSheet.create({
  fixed: { marginBottom: spacing.md },
  note: { marginBottom: spacing.lg },
  banner: { marginBottom: spacing.lg },
  cancel: { marginTop: spacing.sm },
});
