// Test-only system identity; production uses luci-base's native module.
export function getuid() { return 0; }
export function getspnam() { return { pwdp: 'test-password-hash' }; }
