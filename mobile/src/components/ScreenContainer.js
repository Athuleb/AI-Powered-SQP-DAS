import { KeyboardAvoidingView, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors } from '../constants/colors';
import { sizes, spacing } from '../constants/layout';

/**
 * Standard screen wrapper: background, safe-area aware padding, optional
 * pull-to-refresh, keyboard avoidance and a max content width for large phones.
 *
 * - `scroll={false}`: plain container, for screens that render their own FlatList.
 * - `hasTabBar`: skip the bottom inset (the tab bar already handles it).
 * - `keyboardAware`: lift content above the keyboard (forms).
 */
export default function ScreenContainer({
  children,
  scroll = true,
  hasTabBar = false,
  keyboardAware = false,
  onRefresh,
  refreshing = false,
  contentStyle,
  style,
}) {
  const insets = useSafeAreaInsets();
  const bottomInset = hasTabBar ? 0 : insets.bottom;

  const body = scroll ? (
    <ScrollView
      style={styles.flex}
      contentContainerStyle={[
        styles.content,
        {
          paddingBottom: spacing.xxl + bottomInset,
          paddingLeft: spacing.lg + insets.left,
          paddingRight: spacing.lg + insets.right,
        },
        contentStyle,
      ]}
      keyboardShouldPersistTaps="handled"
      showsVerticalScrollIndicator={false}
      refreshControl={
        onRefresh ? (
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[colors.primary]} />
        ) : undefined
      }
    >
      {children}
    </ScrollView>
  ) : (
    <View style={[styles.flex, { paddingBottom: bottomInset }, contentStyle]}>{children}</View>
  );

  return (
    <KeyboardAvoidingView
      style={[styles.flex, styles.root, style]}
      behavior={keyboardAware ? 'padding' : undefined}
      enabled={keyboardAware}
    >
      {body}
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  root: { backgroundColor: colors.background },
  content: {
    flexGrow: 1,
    paddingTop: spacing.lg,
    width: '100%',
    maxWidth: sizes.maxContentWidth,
    alignSelf: 'center',
  },
});
