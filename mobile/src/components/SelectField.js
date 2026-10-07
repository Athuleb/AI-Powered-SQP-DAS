import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useState } from 'react';
import { FlatList, Modal, Pressable, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors } from '../constants/colors';
import { radius, sizes, spacing } from '../constants/layout';
import AppText from './AppText';

/**
 * Dropdown-style picker. Opens a bottom sheet listing `options`
 * ([{ value, label, description? }]). Same look as AppInput.
 */
export default function SelectField({
  label,
  value,
  options,
  onChange,
  placeholder = 'Select…',
  error,
  helper,
  disabled = false,
  icon,
  style,
}) {
  const [open, setOpen] = useState(false);
  const insets = useSafeAreaInsets();
  const selected = options.find((option) => option.value === value);
  const borderColor = error ? colors.error : colors.border;

  const choose = (option) => {
    setOpen(false);
    onChange(option.value);
  };

  return (
    <View style={[styles.wrapper, style]}>
      {label ? (
        <AppText variant="label" color={colors.textSecondary} style={styles.label}>
          {label}
        </AppText>
      ) : null}
      <Pressable
        onPress={() => setOpen(true)}
        disabled={disabled}
        accessibilityRole="button"
        accessibilityLabel={`${label ?? 'Select'}: ${selected?.label ?? 'none selected'}`}
        style={[styles.field, { borderColor }, disabled && styles.fieldDisabled]}
      >
        {icon ? (
          <MaterialCommunityIcons
            name={icon}
            size={20}
            color={colors.textMuted}
            style={styles.icon}
          />
        ) : null}
        <AppText
          variant="body"
          color={selected ? colors.textPrimary : colors.textMuted}
          numberOfLines={1}
          style={styles.value}
        >
          {selected?.label ?? placeholder}
        </AppText>
        <MaterialCommunityIcons name="chevron-down" size={22} color={colors.textMuted} />
      </Pressable>
      {error ? (
        <AppText variant="caption" color={colors.error} style={styles.message}>
          {error}
        </AppText>
      ) : helper ? (
        <AppText variant="caption" color={colors.textMuted} style={styles.message}>
          {helper}
        </AppText>
      ) : null}

      <Modal
        visible={open}
        transparent
        animationType="slide"
        onRequestClose={() => setOpen(false)}
        statusBarTranslucent
      >
        <Pressable
          style={styles.backdrop}
          onPress={() => setOpen(false)}
          accessibilityLabel="Close"
        />
        <View style={[styles.sheet, { paddingBottom: insets.bottom + spacing.md }]}>
          <View style={styles.sheetHeader}>
            <AppText variant="h3" style={styles.value}>
              {label ?? 'Select'}
            </AppText>
            <Pressable onPress={() => setOpen(false)} hitSlop={10} accessibilityRole="button">
              <MaterialCommunityIcons name="close" size={24} color={colors.textSecondary} />
            </Pressable>
          </View>
          <FlatList
            data={options}
            keyExtractor={(option) => String(option.value)}
            renderItem={({ item }) => {
              const active = item.value === value;
              return (
                <Pressable
                  onPress={() => choose(item)}
                  accessibilityRole="button"
                  accessibilityState={{ selected: active }}
                  style={[styles.option, active && styles.optionActive]}
                >
                  <View style={styles.value}>
                    <AppText
                      variant="bodyStrong"
                      color={active ? colors.primary : colors.textPrimary}
                    >
                      {item.label}
                    </AppText>
                    {item.description ? (
                      <AppText variant="caption" color={colors.textSecondary}>
                        {item.description}
                      </AppText>
                    ) : null}
                  </View>
                  {active ? (
                    <MaterialCommunityIcons name="check" size={20} color={colors.primary} />
                  ) : null}
                </Pressable>
              );
            }}
            ListEmptyComponent={
              <AppText variant="body" color={colors.textSecondary} style={styles.empty}>
                No options available.
              </AppText>
            }
          />
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { marginBottom: spacing.lg },
  label: { marginBottom: spacing.xs },
  field: {
    minHeight: sizes.inputHeight,
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    paddingHorizontal: spacing.md,
  },
  fieldDisabled: { backgroundColor: colors.surfaceMuted, opacity: 0.7 },
  icon: { marginRight: spacing.sm },
  value: { flex: 1 },
  message: { marginTop: spacing.xs },
  backdrop: { flex: 1, backgroundColor: colors.overlay },
  sheet: {
    maxHeight: '70%',
    backgroundColor: colors.surface,
    borderTopLeftRadius: radius.lg + 4,
    borderTopRightRadius: radius.lg + 4,
    paddingTop: spacing.lg,
  },
  sheetHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.md,
  },
  option: {
    flexDirection: 'row',
    alignItems: 'center',
    minHeight: sizes.touchTarget,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.border,
  },
  optionActive: { backgroundColor: colors.primaryLight },
  empty: { textAlign: 'center', padding: spacing.xl },
});
