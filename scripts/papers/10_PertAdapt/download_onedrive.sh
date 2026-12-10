#!/bin/bash
# Anonymous ("anyone with the link") download from the PertAdapt authors' OneDrive share (README "Dataset Download").
# No login/credentials: a guest FedAuth cookie is issued by visiting the public share link.
SHARE='https://mbzuaiac-my.sharepoint.com/:f:/g/personal/ding_bai_mbzuai_ac_ae/IgDPdzo_YIYxQrXsvlJj5XGJAY3JZS3lyGlx_sQguzA-c2g?e=esfrXG'
B="https://mbzuaiac-my.sharepoint.com/personal/ding_bai_mbzuai_ac_ae"; R=/personal/ding_bai_mbzuai_ac_ae/Documents/PertAdapt
D=/data/rba/raw/pertadapt_onedrive; CJ=/data/rba/cache/10_PertAdapt/od_cookie.txt; mkdir -p $D/norman
cookie(){ rm -f $CJ; curl -s -L -o /dev/null -c $CJ "$SHARE"; }
uid(){ # folder, name
  curl -s -b $CJ -H 'Accept: application/json;odata=nometadata' "$B/_api/web/GetFolderByServerRelativeUrl('$1')/Files?\$select=Name,UniqueId" \
   | python3 -c "import sys,json; print([f['UniqueId'] for f in json.load(sys.stdin)['value'] if f['Name']=='$2'][0])"; }
dl(){ cookie; u=$(uid "$1" "$2"); curl -s -f -L -b $CJ -o "$3" "$B/_layouts/15/download.aspx?UniqueId=$u" && echo "ok $2 $u $(stat -c %s $3)" || echo "FAIL $2"; }
for f in scfoundation_genes.txt norman_magnitude_mse.csv norman_magnitude_mse.xlsx scaling_trend.pkl go_mask_19264.npz go.csv models.ckpt; do
  [ -s $D/$f ] || dl $R $f $D/$f; done
f=perturb_processed.h5ad; [ -s $D/norman/$f ] || dl $R/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount $f $D/norman/$f
(cd $D && md5sum *.* norman/* > MD5SUMS); echo DONE
