static int sys_open(const char *p) {
    int r;
    __asm__ volatile("int $0x80" : "=a"(r) : "a"(5), "b"(p), "c"(0), "d"(0));
    return r;
}

static int sys_read(int fd, void *b, int n) {
    int r;
    __asm__ volatile("int $0x80" : "=a"(r) : "a"(3), "b"(fd), "c"(b), "d"(n));
    return r;
}

int diffmain(const char *p1, const char *p2) {
    int f1 = sys_open(p1);
    int f2 = sys_open(p2);
    if (f1 < 0 || f2 < 0) return 255;
    static char b1[4096], b2[4096];
    int n1, n2, i;
    for (;;) {
        n1 = sys_read(f1, b1, 4096);
        n2 = sys_read(f2, b2, 4096);
        if (n1 != n2) return 255;
        if (n1 <= 0) return 0;
        for (i = 0; i < n1; i++)
            if (b1[i] != b2[i]) return 255;
    }
}

__asm__(
".globl _start\n"
"_start:\n"
"   movl 8(%esp), %eax\n"
"   movl 12(%esp), %edx\n"
"   pushl %edx\n"
"   pushl %eax\n"
"   call diffmain\n"
"   movl %eax, %ebx\n"
"   movl $1, %eax\n"
"   int $0x80\n"
);
