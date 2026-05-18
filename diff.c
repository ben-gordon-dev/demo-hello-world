#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { char **v; int n; } File;

static File slurp(const char *path) {
    FILE *fp = fopen(path, "r");
    if (!fp) exit(255);
    File f = {NULL, 0};
    int cap = 0;
    char *line = NULL;
    size_t lcap = 0;
    ssize_t len;
    while ((len = getline(&line, &lcap, fp)) != -1) {
        if (f.n == cap) {
            cap = cap ? cap * 2 : 64;
            f.v = realloc(f.v, cap * sizeof(char *));
        }
        f.v[f.n++] = strdup(line);
    }
    free(line);
    fclose(fp);
    return f;
}

static int *L;
static int N, M;
#define LCS(i, j) L[(i) * (M + 1) + (j)]

static void compute(File a, File b) {
    N = a.n; M = b.n;
    L = calloc((size_t)(N + 1) * (M + 1), sizeof(int));
    for (int i = 1; i <= N; i++)
        for (int j = 1; j <= M; j++)
            LCS(i, j) = strcmp(a.v[i - 1], b.v[j - 1]) == 0
                ? LCS(i - 1, j - 1) + 1
                : (LCS(i - 1, j) > LCS(i, j - 1) ? LCS(i - 1, j) : LCS(i, j - 1));
}

typedef struct { char t; int ai, bi; } Op;

static Op *ops;
static int nops;

static void script(File a, File b) {
    ops = malloc((size_t)(N + M + 1) * sizeof(Op));
    nops = 0;
    int i = N, j = M;
    while (i > 0 || j > 0) {
        if (i > 0 && j > 0 && strcmp(a.v[i - 1], b.v[j - 1]) == 0) {
            ops[nops++] = (Op){'=', i, j}; i--; j--;
        } else if (j > 0 && (i == 0 || LCS(i, j - 1) >= LCS(i - 1, j))) {
            ops[nops++] = (Op){'+', i, j}; j--;
        } else {
            ops[nops++] = (Op){'-', i, j}; i--;
        }
    }
    for (int k = 0; k < nops / 2; k++) {
        Op t = ops[k]; ops[k] = ops[nops - 1 - k]; ops[nops - 1 - k] = t;
    }
}

static void prange(int s, int e) {
    if (s == e) printf("%d", s);
    else printf("%d,%d", s, e);
}

static void newline_if_missing(const char *s) {
    size_t l = strlen(s);
    if (l == 0 || s[l - 1] != '\n') printf("\n\\ No newline at end of file\n");
}

static int emit(File a, File b) {
    int diffs = 0, k = 0;
    while (k < nops) {
        while (k < nops && ops[k].t == '=') k++;
        if (k >= nops) break;
        int s = k;
        while (k < nops && ops[k].t != '=') k++;

        int da = 0, db = 0;
        int as = 0, ae = 0, bs = 0, be = 0;
        for (int m = s; m < k; m++) {
            if (ops[m].t == '-') {
                if (!da) as = ops[m].ai;
                ae = ops[m].ai; da++;
            } else {
                if (!db) bs = ops[m].bi;
                be = ops[m].bi; db++;
            }
        }

        char op = da && db ? 'c' : (da ? 'd' : 'a');
        if (op == 'a') {
            int prev = s > 0 ? ops[s - 1].ai : 0;
            printf("%d", prev);
        } else {
            prange(as, ae);
        }
        putchar(op);
        if (op == 'd') {
            int prev = s > 0 ? ops[s - 1].bi : 0;
            printf("%d", prev);
        } else {
            prange(bs, be);
        }
        putchar('\n');

        for (int m = s; m < k; m++) {
            if (ops[m].t == '-') {
                printf("< %s", a.v[ops[m].ai - 1]);
                newline_if_missing(a.v[ops[m].ai - 1]);
            }
        }
        if (op == 'c') printf("---\n");
        for (int m = s; m < k; m++) {
            if (ops[m].t == '+') {
                printf("> %s", b.v[ops[m].bi - 1]);
                newline_if_missing(b.v[ops[m].bi - 1]);
            }
        }
        diffs = 1;
    }
    return diffs;
}

int main(int argc, char **argv) {
    if (argc != 3) return 255;
    File a = slurp(argv[1]);
    File b = slurp(argv[2]);
    compute(a, b);
    script(a, b);
    return emit(a, b) ? 1 : 0;
}
