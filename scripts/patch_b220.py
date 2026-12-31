import io, sys

p = '/root/work/instantnoodle-xnu/userland/src/inject_sb.c'
s = open(p).read()
old = '''static float ca_fps;
static IMP ca_animation_init, ca_animation_range, ca_link_range, ca_link_fps, ca_screen_fps;'''
new = '''static float ca_fps;
static float ca_cap;            /* ca_cap=N: the rate the screen and animations are held to (60 on the 60 Hz panel) */
static IMP ca_animation_init, ca_animation_range, ca_link_range, ca_link_fps, ca_screen_fps;'''
assert old in s
s = s.replace(old, new, 1)

old = '''ca_lifted(void)
{
	return (ca_range){ 30, ca_fps, ca_fps };
}'''
new = '''ca_lifted(void)
{
	float fps = ca_cap > 0 ? ca_cap : ca_fps;

	return (ca_range){ 30, fps, fps };
}'''
assert old in s
s = s.replace(old, new, 1)

old = '''ca_maximum_fps(__unused id self, __unused SEL selector)
{
	return (long)ca_fps;
}'''
new = '''ca_maximum_fps(__unused id self, __unused SEL selector)
{
	return (long)(ca_cap > 0 ? ca_cap : ca_fps);
}'''
assert old in s
s = s.replace(old, new, 1)

old = '''	if (ca_fps <= 60 || ca_fps > 240) {
		ca_fps = 0;
		return;
	}
	ca_screen_fps = ca_hook("UIScreen", "maximumFramesPerSecond", (IMP)ca_maximum_fps);'''
new = '''	if (ca_fps <= 60 || ca_fps > 240) {
		ca_fps = 0;
		return;
	}
	if ((arg = strstr(args, "ca_cap=")) != NULL && (arg == args || arg[-1] == ' ')) {
		ca_cap = (float)atoi(arg + 7);
		if (ca_cap < 30 || ca_cap > ca_fps) {
			ca_cap = 0;
		}
	}
	ca_screen_fps = ca_hook("UIScreen", "maximumFramesPerSecond", (IMP)ca_maximum_fps);'''
assert old in s
s = s.replace(old, new, 1)

old = '''	say("redwood: ca_fps=%d: animations %s, display links %s\\n", (int)ca_fps,
	    ca_animation_init ? "lifted" : "NOT lifted", ca_link_range ? "lifted" : "NOT lifted");'''
new = '''	say("redwood: ca_fps=%d ca_cap=%d: animations %s, display links %s\\n", (int)ca_fps, (int)ca_cap,
	    ca_animation_init ? "lifted" : "NOT lifted", ca_link_range ? "lifted" : "NOT lifted");'''
assert old in s
s = s.replace(old, new, 1)

old = '''		say("redwood: ca_fps=%d: UIScreen's own maximumFramesPerSecond: %ld\\n", (int)ca_fps, screen && ca_screen_fps ?'''
new = '''		say("redwood: ca_fps=%d ca_cap=%d: UIScreen's own maximumFramesPerSecond: %ld\\n", (int)ca_fps, (int)ca_cap, screen && ca_screen_fps ?'''
assert old in s
s = s.replace(old, new, 1)
open(p, 'w').write(s)

p2 = '/root/work/instantnoodle-xnu/userland/src/inject.c'
s = open(p2).read()
old = '''#define EDGE_TOP        (16.0 / 812)
#define EDGE_BOTTOM     (34.0 / 812)    /* the strip below the applications' content, where the home bar is */'''
new = '''#define EDGE_TOP        (32.0 / 812)    /* the status bar and a fingertip's reach from the top edge */
#define EDGE_BOTTOM     (50.0 / 812)    /* the home bar plus a fingertip's reach from the bottom edge */'''
assert old in s
s = s.replace(old, new, 1)
open(p2, 'w').write(s)
print('patched')
