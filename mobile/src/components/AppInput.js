import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useState } from 'react';
import { Pressable, StyleSheet, TextInput, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, sizes, spacing } from '../constants/layout';
import { MAX_FONT_SCALE } from '../constants/typography';
import AppText from './AppText';

export default function AppInput({
  label,
  error,
  helper,
  icon,
  secureTextEntry = false,
  multiline = false,
  editable = true,
  inputRef,
  style,
  ...rest
}) {
  const [focused, setFocused] = useState(false);
  const [hidden, setHidden] = useState(secureTextEntry);
  const borderColor = error ? colors.error : focused ? colors.primary : colors.border;

  return (
    <View style={[styles.wrapper, style]}>
      {label ? (
        <AppText variant="label" color={colors.textSecondary} style={styles.label}>
          {label}
        </AppText>
      ) : null}
      <View
        style={[
          styles.field,
          multiline && styles.fieldMultiline,
          { borderColor },
          !editable && styles.fieldDisabled,
        ]}
      >
        {icon ? (
          <MaterialCommunityIcons
            name={icon}
            size={20}
            color={colors.textMuted}
            style={styles.icon}
          />
        ) : null}
        <TextInput
          ref={inputRef}
          style={[styles.input, multiline && styles.inputMultiline]}
          placeholderTextColor={colors.textMuted}
          secureTextEntry={hidden}
          multiline={multiline}
          editable={editable}
          maxFontSizeMultiplier={MAX_FONT_SCALE}
          textAlignVertical={multiline ? 'top' : 'center'}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          accessibilityLabel={label}
          {...rest}
        />
        {secureTextEntry ? (
          <Pressable
            onPress={() => setHidden((value) => !value)}
            hitSlop={8}
            accessibilityRole="button"
            accessibilityLabel={hidden ? 'Show password' : 'Hide password'}
          >
            <MaterialCommunityIcons
              name={hidden ? 'eye-outline' : 'eye-off-outline'}
              size={20}
              color={colors.textMuted}
            />
          </Pressable>
        ) : null}
      </View>
      {error ? (
        <AppText variant="caption" color={colors.error} style={styles.message}>
          {error}
        </AppText>
      ) : helper ? (
        <AppText variant="caption" color={colors.textMuted} style={styles.message}>
          {helper}
        </AppText>
      ) : null}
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
  fieldMultiline: { alignItems: 'flex-start', paddingVertical: spacing.sm },
  fieldDisabled: { backgroundColor: colors.surfaceMuted },
  icon: { marginRight: spacing.sm },
  input: { flex: 1, fontSize: 15, color: colors.textPrimary, paddingVertical: spacing.sm },
  inputMultiline: { minHeight: 84 },
  message: { marginTop: spacing.xs },
});
