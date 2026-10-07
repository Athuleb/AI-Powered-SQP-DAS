import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import { formatDate } from '../utils/formatters';
import AppCard from './AppCard';
import AppText from './AppText';
import IconBadge from './IconBadge';
import StatusBadge from './StatusBadge';

const TYPE_STYLES = {
  PDF: { icon: 'file-pdf-box', tone: 'error' },
  Excel: { icon: 'file-excel-box', tone: 'success' },
  Word: { icon: 'file-word-box', tone: 'primary' },
  Image: { icon: 'file-image-outline', tone: 'warning' },
};

export default function DocumentCard({ document, style }) {
  const typeStyle = TYPE_STYLES[document.type] ?? { icon: 'file-outline', tone: 'neutral' };

  return (
    <AppCard style={style}>
      <View style={styles.row}>
        <IconBadge icon={typeStyle.icon} tone={typeStyle.tone} size={44} />
        <View style={styles.body}>
          <AppText variant="bodyStrong" numberOfLines={2}>
            {document.name}
          </AppText>
          <AppText variant="caption" color={colors.textSecondary}>
            Type: {document.type} · Size: {document.sizeLabel}
          </AppText>
          <AppText variant="caption" color={colors.textSecondary}>
            Uploaded: {formatDate(document.uploadedAt)}
          </AppText>
          <StatusBadge type="document" value={document.status} style={styles.badge} />
        </View>
      </View>
    </AppCard>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: spacing.md },
  body: { flex: 1, gap: 2 },
  badge: { marginTop: spacing.xs },
});
