##################################################################
# rvscomb : RV shift + combine
#  developed by Akito Tajitsu <akito.tajitsu@nao.ac.jp>
#              2024.11.26 ver.0.01
###################################################################
procedure rvscomb(inlist, outimg)
### Input parameters
 string inlist  {prompt = 'Input Frame List'}
 string outimg  {prompt = 'Output Frame Name\n'}
 int threshold=300  {prompt = 'Count Threshold to Combine'}
 string combine="sum"  {prompt = 'Type of combine operation', enum="sum|average"}
 string reject="none"  {prompt = 'Type of rejection', enum="none|sigclip|avsigclip|minmax"}
 string sample="5160:5780,5790:5940" {prompt= "Sample point for count mesuring"}



begin
real rv, mean_cnt
string tmplist, tmprv, tmpcont, fname

tmplist=mktemp("rvscomb.tmplist.")

list=inlist

while(fscan(list,fname,rv)==2){
  tmpcont=mktemp("rvscomb.tmpcont.")
  continuum(fname,tmpcont,type="fit",function="spline3",low_rej=2,high_rej=0,niterate=3,interact-,sample=sample,ask="YES")
  imstat(image=tmpcont, field='mean', format-) |scan(mean_cnt)
  imdelete(tmpcont)


  if(mean_cnt > threshold){
    printf(" o Spec:%s , Cont=%g\n", fname, mean_cnt)
    tmprv=mktemp("rvscomb.tmpspec.")
    dopcor(fname,tmprv,rv,isveloc+,add-,dispers+,flux-)
    printf("%s\n",tmprv,>>tmplist)
  }
  else{
    printf(" x Spec:%s , Cont=%g\n", fname, mean_cnt)
  }
}

scombine("@"//tmplist,outimg,combine=combine,reject=reject)

imdelete("@"//tmplist)
delete(tmplist)

bye
end
