# Source-site limitations

These resources returned HTTP 404 on the original website during the authorised capture. They were not fabricated or replaced with unrelated content. The full machine-readable list is in `site/site-manifest.json`.

## Historical procedure links

Fourteen old procedure paths still appear in historical content but no longer resolve on the source site:

```text
/plastic-surgery-procedures/body-surgery/brachioplasty/
/plastic-surgery-procedures/face-surgery/blepharoplasty/
/plastic-surgery-procedures/face-surgery/facelift/
/plastic-surgery-procedures/face-surgery/neck-lift/
/plastic-surgery-procedures/face-surgery/prominent-ear-otoplasty/
/plastic-surgery-procedures/hand-surgeon/nerve-repair-and-reconstruction-surgery/
/plastic-surgery-procedures/hand-surgeon/neuroma-surgery/
/plastic-surgery-procedures/hand-surgeon/tendon-repair-and-reconstruction-surgery/
/plastic-surgery-procedures/hand-surgery/cubital-tunnel-syndrome-and-decompression/
/plastic-surgery-procedures/hand-surgery/dupuytrens-disease-surgery/
/plastic-surgery-procedures/hand-surgery/joint-replacement-surgey/
/plastic-surgery-procedures/hand-surgery/thumb-base-arthritis-and-trapeziectomy-surgery/
/plastic-surgery-procedures/hand-surgery/trigger-finger-or-thumb-surgery/
/plastic-surgery-procedures/non-surgical/dermal-fillers/
```

Some procedures now have newer pages. Confirm the clinic's preferred destinations before changing historical links, especially where a procedure may have been withdrawn.

## Missing documents

```text
/wp-content/uploads/2018/12/Brow-Lift.pdf
/wp-content/uploads/2018/12/Prominent-Ear-Surgery.pdf
/wp-content/uploads/2024/05/Chin-Liposuction.pdf
```

## Unused form-plugin graphics

Twelve image URLs referenced by the original form-plugin CSS also returned 404. These concern optional image-editing, camera and phone-country-selector widgets, not visible graphics on the tested contact page. The stylesheet has been preserved rather than redesigned.

## Backend access

The public website does not provide the original WordPress database, administrative editing interface or form-delivery configuration. Those are not part of this static rebuild. Form delivery is intentionally disabled, with a clear notice on submission, pending an approved backend.
