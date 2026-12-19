#include <stdio.h>
#include <stdlib.h>
int main()
{
 int *pi;
 float *pj;
 pi=(int *) malloc(sizeof(int));
 pj=(float *) malloc(sizeof(float));
 printf("integer=%d,float=%f",*pi,*pj);
 free(pi);
 free(pj);
 return 0; int a, b;
}