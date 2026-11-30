"""UrbanScope — Streamlit prototype. Run: streamlit run app.py"""
import io, json, base64
import numpy as np
import cv2
import pandas as pd
import streamlit as st
from PIL import Image
from engine import RasterInput, load_image, classify_baseline, render_overlay, result_stats, png_bytes, mask_png, classify_multispectral, mask_geojson
import storage

st.set_page_config(page_title='UrbanScope | Land-Cover Explorer', page_icon='🛰️', layout='wide', initial_sidebar_state='expanded')

# Accessible light workspace, intentionally designed to remain readable on typical laptop displays.
st.markdown("""<style>
/* Foundation */
:root { color-scheme: light; }
html, body, [data-testid="stAppViewContainer"], .stApp {
    background: #f4f8fa !important;
    color: #162c36 !important;
}
[data-testid="stHeader"] { background: #f4f8fa !important; }
[data-testid="stToolbar"] { color: #142f3b !important; }
.block-container { max-width: 1320px; padding: 1.55rem 2.25rem 5rem; }
p, li, .stMarkdown { line-height: 1.55; }
h1, h2, h3, h4 { color: #143542 !important; letter-spacing: -.025em; }
/* Sidebar */
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {
    background: #ffffff !important;
}
[data-testid="stSidebar"] { border-right: 1px solid #d4e2e7 !important; }
[data-testid="stSidebar"] * { color: #193541; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color: #234858 !important; font-weight: 650; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #526c79 !important; }
[data-testid="stSidebar"] h2 { margin-bottom: .2rem; }
/* Field labels and controls */
[data-testid="stWidgetLabel"] p { font-weight: 650 !important; color: #234451 !important; }
[data-baseweb="select"] > div, [data-baseweb="input"] > div,
[data-testid="stFileUploader"], [data-testid="stFileUploaderDropzone"] {
    background: #ffffff !important; color: #14313c !important;
    border-color: #bacfd6 !important; border-radius: 10px !important;
}
[data-baseweb="select"] * { color: #14313c !important; }
[data-baseweb="popover"] { background: white !important; }
[data-testid="stRadio"] label { padding: .12rem 0; }
[data-testid="stRadio"] p, [data-testid="stCheckbox"] p { color: #203e4c !important; }
/* Major buttons */
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
    background: #096f62 !important; border: 1px solid #096f62 !important;
    color: white !important; font-weight: 700 !important; border-radius: 10px;
    box-shadow: 0 4px 10px rgba(5, 98, 89, .12);
}
.stButton button, .stDownloadButton button {
    border-radius: 10px !important; border-color: #b7cfd5 !important;
    font-weight: 600 !important;
}
/* Tabs, metrics, visual section cards */
[data-testid="stTabs"] [role="tablist"] { gap: .6rem; border-bottom: 1px solid #d7e4e9; }
[data-testid="stTabs"] button { font-weight: 700; color: #315461; }
[data-testid="stTabs"] button[aria-selected="true"] { color: #006f62 !important; }
[data-testid="stMetric"] {
    background: white; border: 1px solid #d2e2e5;
    border-top: 4px solid #0c9b81; border-radius: 13px;
    padding: 1.05rem 1.2rem; box-shadow: 0 4px 15px rgba(17,61,75,.045);
}
[data-testid="stMetricLabel"] p { color: #47606b !important; font-weight: 650; }
[data-testid="stMetricValue"] { color: #123a43 !important; }
[data-testid="stAlert"] { border-radius: 10px; }
[data-testid="stImage"] img { border-radius: 12px; }
[data-testid="stExpander"] { background: #fff; border-radius: 12px; }
/* Hero uses one dark accent on a predominantly light, accessible site */
.us-hero {
    background: linear-gradient(111deg, #073f49 0%, #086456 72%, #0b7c65 100%);
    color: #fff !important; border-radius: 20px; padding: 31px 39px 35px;
    margin: 2px 0 21px; box-shadow: 0 12px 27px rgba(13,75,76,.15);
    position: relative; overflow: hidden;
}
.us-hero:after { content: ''; position: absolute; width: 280px; height: 280px;
    right: -60px; top: -138px; border-radius: 50%; border: 50px solid rgba(255,255,255,.075); }
.us-eyebrow { font-size: .76rem; font-weight: 780; color: #adf9d5 !important; letter-spacing: .15em; margin-bottom: .5rem; }
.us-hero h1 { font-size: clamp(2.4rem,4.5vw,3.5rem); color: #fff !important; letter-spacing:-.045em; margin: 0; line-height: 1.12; }
.us-hero p { color: #e5fff4 !important; font-size: 1.07rem; margin: .8rem 0 0; max-width: 740px; line-height: 1.65; }
.us-kicker { color: #0b7567 !important; font-size: .77rem; font-weight: 800;
    text-transform: uppercase; letter-spacing: .12em; margin: .75rem 0 .22rem; }
.us-note { background: #eaf5f3; border-left: 4px solid #0a8b77; border-radius: 8px;
    padding: 13px 16px; color: #24515b; margin: 12px 0 16px; }
.us-steps { display: flex; gap: .85rem; flex-wrap: wrap; margin: .2rem 0 1.25rem; }
.us-step { flex: 1 1 190px; background: #fff; border: 1px solid #d5e5e7;
    padding: 16px 16px; border-radius: 13px; color: #254652; font-weight: 600; }
.us-step b { display: inline-flex; align-items: center; justify-content: center;
    border-radius: 50%; width: 26px; height: 26px; color: #fff; background: #0c8371; margin-right: 9px; }
.us-footnote {font-size: .84rem; color: #5b7480; }
/* Avoid poor contrast for markdown in custom components */
.us-hero *, .us-step *, .us-note * { box-sizing: border-box; }
@media (max-width: 750px) {
    .block-container {padding: 1rem .95rem 3rem;}
    .us-hero {padding: 24px 22px;}
    .us-hero h1 {font-size: 2.35rem;}
    .us-steps { gap: .45rem; }
}
</style>""", unsafe_allow_html=True)

st.markdown("""<div class="us-hero">
<div class="us-eyebrow">URBANSCOPE  /  LAND-COVER EXPLORER</div>
<h1>See the bigger picture.</h1>
<p>Turn satellite and aerial imagery into a clearer view of the landscape. Highlight likely vegetation or built-up areas, compare the results, and export your analysis—all in your browser.</p>
</div>""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown('### ⚙️ Analysis settings')
    st.caption('YOUR CLASSIFICATION CONTROLS')
    mode=st.radio('Target land cover',['Forest','Urban'])
    method=st.selectbox('Classification method',['Traditional image analysis (RGB / Landsat)'])
    sensitivity=st.slider('RGB detection sensitivity',0,100,50,help='Lower values produce a stricter, more conservative RGB mask. Landsat NDVI/NDBI uses fixed thresholds.')
    opacity=st.slider('Overlay opacity',0.15,0.90,0.55)
    st.caption('RGB classification is a visual estimate, especially unreliable for brown/leaf-off trees. Upload an ordered Landsat B1–B6 GeoTIFF for NDVI/NDBI analysis.')

tab_analysis,tab_history,tab_about=st.tabs(['🗺️  Analyze imagery','🗂️  Saved analyses','ⓘ  About & limitations'])
with tab_analysis:
    st.markdown('<div class="us-kicker">01 / Start an analysis</div><div class="us-steps"><div class="us-step"><b>1</b> Select imagery</div><div class="us-step"><b>2</b> Choose land cover</div><div class="us-step"><b>3</b> Explore &amp; export</div></div>', unsafe_allow_html=True)
    source=st.radio('Select an image source',['Upload image','Choose location on map'],horizontal=True)
    raster=None
    if source=='Upload image':
        file=st.file_uploader('Upload JPG, PNG, TIFF or GeoTIFF',type=['jpg','jpeg','png','tif','tiff'])
        landsat = st.checkbox('This GeoTIFF contains ordered Landsat 8/9 bands B1–B6', value=bool(file and file.name.lower().startswith(('lc08','lc09'))), disabled=not(file and file.name.lower().endswith(('.tif','.tiff'))), help='For Landsat stacks only: B4 red, B5 NIR, B6 SWIR1. Do not enable on standard RGB GeoTIFFs.')
        if file:
            try: raster=load_image(file.getvalue(),file.name,landsat=landsat)
            except Exception as exc: st.error(f'Could not open image: {exc}')
    else:
        st.caption('Map-source imagery is requested from Esri World Imagery. Internet access and source terms apply. Attribution: Esri and imagery providers.')
        try:
            import folium
            from streamlit_folium import st_folium
            import requests
            from rasterio.transform import from_bounds
            from rasterio.crs import CRS
            center=st.session_state.get('map_center',[38.9,-77.04])
            fmap=folium.Map(location=center,zoom_start=12,tiles=None)
            folium.TileLayer(tiles='OpenStreetMap',name='Street map').add_to(fmap)
            folium.TileLayer(tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',attr='Esri, imagery providers',name='Satellite imagery',overlay=False).add_to(fmap)
            folium.LayerControl().add_to(fmap)
            info=st_folium(fmap,height=400,width=None,key='map')
            st.caption('Pan and zoom the map, then click "Use current map area" to fetch a 768 × 768 pixel image of the visible bounds.')
            if st.button('Use current map area',type='primary'):
                bounds=info.get('bounds') if info else None
                if not bounds: st.warning('Please interact with the map, then try again.')
                else:
                    sw,ne=bounds['_southWest'],bounds['_northEast']
                    west,south,east,north=sw['lng'],sw['lat'],ne['lng'],ne['lat']
                    if east<=west or north<=south or abs(east-west)>1.5 or abs(north-south)>1.5:
                        st.error('Select a smaller area that does not cross the international date line (maximum 1.5 degrees).')
                    else:
                        endpoint='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export'
                        params={'bbox':f'{west},{south},{east},{north}','bboxSR':4326,'imageSR':4326,'size':'768,768','format':'png','f':'image'}
                        response=requests.get(endpoint,params=params,timeout=25)
                        response.raise_for_status()
                        if not response.headers.get('Content-Type','').startswith('image/'):
                            raise ValueError('The imagery provider did not return an image.')
                        rgb=np.asarray(Image.open(io.BytesIO(response.content)).convert('RGB'))
                        transform=from_bounds(west,south,east,north,rgb.shape[1],rgb.shape[0])
                        st.session_state['map_raster']=(rgb,transform,CRS.from_epsg(4326),f'Map [{west:.4f},{south:.4f},{east:.4f},{north:.4f}]')
            if 'map_raster' in st.session_state:
                rgb,transform,crs,src=st.session_state['map_raster']
                raster=RasterInput(rgb,transform,crs,src)
        except ImportError: st.error('Map mode requires folium, streamlit-folium, requests, and rasterio.')
        except Exception as exc: st.error(f'Map imagery request failed: {exc}')
    if raster is not None:
        st.divider()
        st.markdown('<div class="us-kicker">02 &nbsp; / &nbsp; Your analysis</div>',unsafe_allow_html=True)
        st.subheader('Analysis results')
        rgb=raster.rgb
        if rgb.shape[0]*rgb.shape[1]>7_000_000:
            st.warning('Large image: processing a reduced preview; downsampled pixel-level classification and boundaries are approximate.')
            ratio=(7_000_000/(rgb.shape[0]*rgb.shape[1]))**.5
            new_width=max(1,int(rgb.shape[1]*ratio)); new_height=max(1,int(rgb.shape[0]*ratio))
            rgb=np.asarray(Image.fromarray(rgb).resize((new_width,new_height)))
            if raster.spectral is not None:
                raster.spectral = {k:cv2.resize(v,(new_width,new_height),interpolation=cv2.INTER_AREA) for k,v in raster.spectral.items()}
            if raster.valid is not None:
                raster.valid = cv2.resize(raster.valid.astype(np.uint8),(new_width,new_height),interpolation=cv2.INTER_NEAREST).astype(bool)
            raster.transform=raster.transform * raster.transform.scale(raster.rgb.shape[1]/new_width,raster.rgb.shape[0]/new_height) if raster.transform is not None else None
        try:
            if raster.spectral is not None:
                mask=classify_multispectral(raster.spectral,mode,raster.valid)
                st.success('Multispectral mode: Landsat NDVI/NDBI threshold segmentation. No AI training needed.')
            else:
                mask=classify_baseline(rgb,mode,sensitivity)
                st.info('RGB-only estimate: color and neighborhood filtering. Leaf-off trees and roofs can still be misclassified; for stronger evidence, use a Landsat multispectral GeoTIFF.')
            overlay=render_overlay(rgb,mask,mode,opacity)
            stats=result_stats(mask,raster.transform,raster.crs)
            if raster.valid is not None:
                valid_count=int(raster.valid.sum())
                stats['coverage_percent'] = round(100 * int((mask & raster.valid).sum())/valid_count,2) if valid_count else 0.0
                stats['valid_pixels'] = valid_count
            c1,c2,c3=st.columns(3)
            c1.metric('Target coverage',f"{stats['coverage_percent']:.2f}%")
            c2.metric('Detected pixels',f"{stats['selected_pixels']:,}")
            c3.metric('Detected area',f"{stats['area_square_kilometers']:.4f} km²" if stats['area_square_kilometers'] is not None else 'Unknown (no geographic scale)')
            st.markdown('<div class="us-kicker">03 &nbsp; / &nbsp; Visual comparison</div>',unsafe_allow_html=True)
            st.subheader('Explore the classified landscape')
            st.caption('Drag the reveal slider to compare the analysis (left) against original imagery (right).')
            reveal = st.slider('Comparison reveal (%)', 0, 100, 50, key='comparison_reveal', help='0 = original image only; 100 = classified overlay only.')
            # Native Streamlit slider is intentionally used here; it continues to work
            # when browsers or hosted platforms restrict JavaScript in HTML iframes.
            split = int(round(rgb.shape[1] * reveal / 100.0))
            comparison_img = rgb.copy()
            comparison_img[:, :split] = overlay[:, :split]
            if 0 < split < rgb.shape[1]:
                comparison_img[:, max(0,split-2):min(rgb.shape[1],split+2)] = [245, 249, 243]
            st.image(comparison_img, caption=f'Classification overlay {reveal}% · Original image {100-reveal}%', use_container_width=True)
            st.markdown('#### Inspect the result')
            a,b=st.columns(2)
            a.image(overlay,caption='Classification overlay',use_container_width=True)
            b.image((mask*255).astype('uint8'),caption='Binary classification mask',use_container_width=True)
            st.bar_chart(pd.DataFrame({'Percent':[stats['coverage_percent'],100-stats['coverage_percent']]},index=[mode,'Other / unclassified']))
            st.caption('Other / unclassified does not mean the opposite land-cover class. Urban and forest classification are independent selections. NDVI vegetation may include grass/crops, not just forest.')
            st.markdown('#### Export your analysis')
            st.download_button('Download overlay PNG',png_bytes(overlay),'urbanscope_overlay.png','image/png')
            st.download_button('Download mask PNG',mask_png(mask),'urbanscope_mask.png','image/png')
            if raster.transform is not None and raster.crs is not None:
                try:
                    geojson = mask_geojson(mask,raster.transform,raster.crs)
                    st.download_button('Download classified polygons (GeoJSON)',geojson,'urbanscope_polygons.geojson','application/geo+json')
                except Exception as exc: st.warning(f'Polygon export unavailable: {exc}')
            st.download_button('Download metrics JSON',json.dumps({'source':raster.source,'target':mode,'method':method,'results':stats},indent=2),'urbanscope_metrics.json','application/json')
            csv='metric,value\n'+''.join(f'{k},{v}\n' for k,v in stats.items())
            st.download_button('Download metrics CSV',csv,'urbanscope_metrics.csv','text/csv')
            if st.button('Save analysis locally',type='primary'):
                ident=storage.save(raster.source,mode,method,stats,png_bytes(rgb),png_bytes(overlay),mask_png(mask))
                st.success(f'Saved analysis {ident}')
            st.warning('Results are provisional. Validate predictions against manually labeled reference areas before making real planning or conservation claims.')
        except Exception as exc: st.error(f'Classification error: {exc}')
with tab_history:
    rows=storage.history()
    if not rows: st.info('No analyses saved yet.')
    else:
        st.dataframe(pd.DataFrame([{'ID':x[0],'Created UTC':x[1],'Source':x[2],'Target':x[3],'Method':x[4],'Coverage %':json.loads(x[5]).get('coverage_percent')} for x in rows]),use_container_width=True)
        selected=st.selectbox('View saved result', [r[0] for r in rows])
        if selected:
            path=storage.DATA/f'{selected}_overlay.png'
            if path.exists(): st.image(str(path),caption=f'Saved overlay: {selected}',use_container_width=True)
with tab_about:
    st.markdown('''**UrbanScope prototype**\n\n- Classical image processing is an exploratory RGB heuristic, not independently validated forest or urban classification.\n- Pretrained AI is not included in this public 24-hour demonstration build because its optional PyTorch dependencies were not installed on the deployment server.\n- Measurements are emitted only when geographic metadata is available, and map imagery is subject to source resolution and licensing.\n- Aerial/satellite imagery often lacks original acquisition dates in image screenshots. No time-change claims are made.\n- Future research: evaluate precision, recall, F1 and IoU against manually annotated reference masks or a compatible land-cover dataset.\n''')
