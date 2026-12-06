#!/usr/bin/env python3
"""Apply KernelSU / SukiSU manual hooks to sm6125 4.14.x kernel source."""

from pathlib import Path
import sys


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    assert count == 1, f"{path}: expected 1 match for anchor, got {count}:\n{old}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def patch_input(root: Path) -> None:
    p = root / "drivers/input/input.c"
    replace_once(
        p,
        "static void input_handle_event(struct input_dev *dev,\n"
        "\t\t\t       unsigned int type, unsigned int code, int value)\n"
        "{\n"
        "\tint disposition = input_get_disposition(dev, type, code, &value);\n",
        "#ifdef CONFIG_KSU\n"
        "extern int ksu_handle_input_handle_event(unsigned int *type, unsigned int *code, int *value);\n"
        "#endif\n\n"
        "static void input_handle_event(struct input_dev *dev,\n"
        "\t\t\t       unsigned int type, unsigned int code, int value)\n"
        "{\n"
        "\tint disposition = input_get_disposition(dev, type, code, &value);\n\n"
        "#ifdef CONFIG_KSU\n"
        "\tksu_handle_input_handle_event(&type, &code, &value);\n"
        "#endif\n",
    )


def patch_devpts(root: Path) -> None:
    p = root / "fs/devpts/inode.c"
    replace_once(
        p,
        "void *devpts_get_priv(struct dentry *dentry)\n{\n",
        "#ifdef CONFIG_KSU\n"
        "extern int ksu_handle_devpts(struct inode*);\n"
        "#endif\n"
        "void *devpts_get_priv(struct dentry *dentry)\n{\n"
        "#ifdef CONFIG_KSU\n"
        "\tksu_handle_devpts(dentry->d_inode);\n"
        "#endif\n",
    )


def patch_exec(root: Path) -> None:
    p = root / "fs/exec.c"
    replace_once(
        p,
        "static int do_execveat_common(int fd, struct filename *filename,\n"
        "\t\t\t      struct user_arg_ptr argv,\n"
        "\t\t\t      struct user_arg_ptr envp,\n"
        "\t\t\t      int flags)\n"
        "{\n"
        "\treturn __do_execve_file(fd, filename, argv, envp, flags, NULL);\n"
        "}",
        "#ifdef CONFIG_KSU\n"
        "extern int ksu_handle_execveat(int *fd, struct filename **filename_ptr, void *argv,\n"
        "\t\t\t       void *envp, int *flags);\n"
        "#endif\n\n"
        "static int do_execveat_common(int fd, struct filename *filename,\n"
        "\t\t\t      struct user_arg_ptr argv,\n"
        "\t\t\t      struct user_arg_ptr envp,\n"
        "\t\t\t      int flags)\n"
        "{\n"
        "#ifdef CONFIG_KSU\n"
        "\tksu_handle_execveat(&fd, &filename, &argv, &envp, &flags);\n"
        "#endif\n"
        "\treturn __do_execve_file(fd, filename, argv, envp, flags, NULL);\n"
        "}",
    )


def patch_namespace(root: Path) -> None:
    p = root / "fs/namespace.c"
    if "int path_umount(" in p.read_text(encoding="utf-8"):
        return
    replace_once(
        p,
        "/*\n * Now umount can handle mount points as well as block devices.",
        "#ifdef CONFIG_KSU\n"
        "static inline bool path_mounted(const struct path *path)\n"
        "{\n"
        "\treturn path->mnt->mnt_root == path->dentry;\n"
        "}\n\n"
        "static int can_umount(const struct path *path, int flags)\n"
        "{\n"
        "\tstruct mount *mnt = real_mount(path->mnt);\n\n"
        "\tif (flags & ~(MNT_FORCE | MNT_DETACH | MNT_EXPIRE | UMOUNT_NOFOLLOW))\n"
        "\t\treturn -EINVAL;\n"
        "\tif (!may_mount())\n"
        "\t\treturn -EPERM;\n"
        "\tif (path->dentry != path->mnt->mnt_root)\n"
        "\t\treturn -EINVAL;\n"
        "\tif (!check_mnt(mnt))\n"
        "\t\treturn -EINVAL;\n"
        "\tif (mnt->mnt.mnt_flags & MNT_LOCKED)\n"
        "\t\treturn -EINVAL;\n"
        "\tif (flags & MNT_FORCE && !capable(CAP_SYS_ADMIN))\n"
        "\t\treturn -EPERM;\n"
        "\treturn 0;\n"
        "}\n\n"
        "int path_umount(struct path *path, int flags)\n"
        "{\n"
        "\tstruct mount *mnt = real_mount(path->mnt);\n"
        "\tint ret;\n\n"
        "\tret = can_umount(path, flags);\n"
        "\tif (!ret)\n"
        "\t\tret = do_umount(mnt, flags);\n\n"
        "\tdput(path->dentry);\n"
        "\tmntput_no_expire(mnt);\n"
        "\treturn ret;\n"
        "}\n"
        "#endif\n\n"
        "/*\n * Now umount can handle mount points as well as block devices.",
    )


def patch_open(root: Path) -> None:
    p = root / "fs/open.c"
    replace_once(
        p,
        "SYSCALL_DEFINE3(faccessat, int, dfd, const char __user *, filename, int, mode)",
        "#ifdef CONFIG_KSU\n"
        "extern int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode,\n"
        "\t\t\t        int *flags);\n"
        "#endif\n\n"
        "SYSCALL_DEFINE3(faccessat, int, dfd, const char __user *, filename, int, mode)",
    )
    replace_once(
        p,
        "\tunsigned int lookup_flags = LOOKUP_FOLLOW;\n\n"
        "\tif (mode & ~S_IRWXO)",
        "\tunsigned int lookup_flags = LOOKUP_FOLLOW;\n\n"
        "#ifdef CONFIG_KSU\n"
        "\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);\n"
        "#endif\n\n"
        "\tif (mode & ~S_IRWXO)",
    )


def patch_read_write(root: Path) -> None:
    p = root / "fs/read_write.c"
    replace_once(
        p,
        "ssize_t vfs_read(struct file *file, char __user *buf, size_t count, loff_t *pos)\n"
        "{\n"
        "\tssize_t ret;\n",
        "#ifdef CONFIG_KSU\n"
        "extern int ksu_handle_vfs_read(struct file **file_ptr, char __user **buf_ptr,\n"
        "\t\t\t       size_t *count_ptr, loff_t **pos);\n"
        "#endif\n\n"
        "ssize_t vfs_read(struct file *file, char __user *buf, size_t count, loff_t *pos)\n"
        "{\n"
        "\tssize_t ret;\n\n"
        "#ifdef CONFIG_KSU\n"
        "\tksu_handle_vfs_read(&file, &buf, &count, &pos);\n"
        "#endif\n",
    )


def patch_stat(root: Path) -> None:
    p = root / "fs/stat.c"
    replace_once(
        p,
        "int vfs_statx(int dfd, const char __user *filename, int flags,",
        "#ifdef CONFIG_KSU\n"
        "extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);\n"
        "#endif\n\n"
        "int vfs_statx(int dfd, const char __user *filename, int flags,",
    )
    replace_once(
        p,
        "\tunsigned int lookup_flags = LOOKUP_FOLLOW | LOOKUP_AUTOMOUNT;\n",
        "\tunsigned int lookup_flags = LOOKUP_FOLLOW | LOOKUP_AUTOMOUNT;\n\n"
        "#ifdef CONFIG_KSU\n"
        "\tksu_handle_stat(&dfd, &filename, &flags);\n"
        "#endif\n",
    )


def patch_selinux(root: Path) -> None:
    p = root / "security/selinux/hooks.c"
    replace_once(
        p,
        "static int check_nnp_nosuid(const struct linux_binprm *bprm,\n"
        "\t\t\t    const struct task_security_struct *old_tsec,\n"
        "\t\t\t    const struct task_security_struct *new_tsec)\n"
        "{\n"
        "\tint nnp = (bprm->unsafe & LSM_UNSAFE_NO_NEW_PRIVS);\n"
        "\tint nosuid = !mnt_may_suid(bprm->file->f_path.mnt);\n"
        "\tint rc;\n"
        "\tu32 av;\n\n"
        "\tif (!nnp && !nosuid)\n"
        "\t\treturn 0; /* neither NNP nor nosuid */\n\n"
        "\tif (new_tsec->sid == old_tsec->sid)\n"
        "\t\treturn 0; /* No change in credentials */\n",
        "static int check_nnp_nosuid(const struct linux_binprm *bprm,\n"
        "\t\t\t    const struct task_security_struct *old_tsec,\n"
        "\t\t\t    const struct task_security_struct *new_tsec)\n"
        "{\n"
        "#ifdef CONFIG_KSU\n"
        "\tstatic u32 ksu_sid;\n"
        "\tchar *secdata;\n"
        "#endif\n"
        "\tint nnp = (bprm->unsafe & LSM_UNSAFE_NO_NEW_PRIVS);\n"
        "\tint nosuid = !mnt_may_suid(bprm->file->f_path.mnt);\n"
        "#ifdef CONFIG_KSU\n"
        "\tint rc, error;\n"
        "\tu32 seclen;\n"
        "#else\n"
        "\tint rc;\n"
        "#endif\n"
        "\tu32 av;\n\n"
        "\tif (!nnp && !nosuid)\n"
        "\t\treturn 0; /* neither NNP nor nosuid */\n\n"
        "\tif (new_tsec->sid == old_tsec->sid)\n"
        "\t\treturn 0; /* No change in credentials */\n\n"
        "#ifdef CONFIG_KSU\n"
        "\tif (!ksu_sid)\n"
        "\t\tsecurity_secctx_to_secid(\"u:r:su:s0\", strlen(\"u:r:su:s0\"), &ksu_sid);\n"
        "\terror = security_secid_to_secctx(old_tsec->sid, &secdata, &seclen);\n"
        "\tif (!error) {\n"
        "\t\trc = strcmp(\"u:r:init:s0\", secdata);\n"
        "\t\tsecurity_release_secctx(secdata, seclen);\n"
        "\t\tif (rc == 0 && new_tsec->sid == ksu_sid)\n"
        "\t\t\treturn 0;\n"
        "\t}\n"
        "#endif\n",
    )


def patch_reboot(root: Path) -> None:
    p = root / "kernel/reboot.c"
    replace_once(
        p,
        "SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,\n"
        "\t\tvoid __user *, arg)\n"
        "{\n"
        "\tstruct pid_namespace *pid_ns = task_active_pid_ns(current);\n"
        "\tchar buffer[256];\n"
        "\tint ret = 0;\n",
        "#ifdef CONFIG_KSU\n"
        "extern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd, void __user **arg);\n"
        "#endif\n\n"
        "SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,\n"
        "\t\tvoid __user *, arg)\n"
        "{\n"
        "\tstruct pid_namespace *pid_ns = task_active_pid_ns(current);\n"
        "\tchar buffer[256];\n"
        "\tint ret = 0;\n\n"
        "#ifdef CONFIG_KSU\n"
        "\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);\n"
        "#endif\n",
    )


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    for fn in (
        patch_input,
        patch_devpts,
        patch_exec,
        patch_namespace,
        patch_open,
        patch_read_write,
        patch_stat,
        patch_selinux,
        patch_reboot,
    ):
        fn(root)
        print(f"Applied {fn.__name__}")


if __name__ == "__main__":
    main()
