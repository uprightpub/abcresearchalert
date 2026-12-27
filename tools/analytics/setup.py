from pathlib import Path
from lxml import html, etree
import json
root=Path('site')
base='https://abcresearchalert.com/'
count=0
for f in root.rglob('*.html'):
    d=html.fromstring(f.read_text(encoding='utf-8'))
    h=d.find('head')
    if h is None:continue
    canon=h.xpath('./link[@rel="canonical"]/@href')
    relative=f.relative_to(root).as_posix()
    expected=base+(relative[:-10] if relative.endswith('index.html') else relative)
    if canon!=[expected]:continue
    for old in h.xpath('./script[@data-abcra-analytics]'):h.remove(old)
    s=etree.SubElement(h,'script',src='/assets/analytics.js',defer='defer',attrib={'data-abcra-analytics':'true'})
    s.text=' '
    if relative=='privacy/index.html':
        for old in d.xpath('//*[@data-analytics-privacy]'):old.getparent().remove(old)
        panel=d.xpath('//div[@class="panel"]')[0]
        section=etree.SubElement(panel,'section',attrib={'data-analytics-privacy':'true'})
        etree.SubElement(section,'h2').text='Optional website analytics'
        etree.SubElement(section,'p').text='Google Analytics 4 measures visits, page use and interactions only after you choose Allow analytics in the footer. Analytics cookies and a local preference may be stored in your browser. Advertising signals and ad personalization are disabled; Google acts as analytics service provider. You may change your choice at any time using the footer controls. Declining analytics does not affect article access or the separate anonymous PDF-request counter.'
        p=etree.SubElement(section,'p');p.text='For details, see '
        a=etree.SubElement(p,'a',href='https://policies.google.com/privacy',target='_blank',rel='noopener');a.text='Google’s privacy policy';a.tail='.'
    f.write_text('<!doctype html>\n'+html.tostring(d,encoding='unicode',method='html'),encoding='utf-8')
    count+=1
assert count>=154,count
(root/'data/analytics-audit.json').write_text(json.dumps({'installed_on_canonical_pages':count,'measurement_id':'G-4D5KQF9Z28','collection':'opt-in only','advertising_signals':False,'privacy_notice':True,'note':'Tag installation audit; GA realtime receipt must be checked separately.'},indent=2)+'\n')
print('Analytics installed on',count,'canonical pages')
