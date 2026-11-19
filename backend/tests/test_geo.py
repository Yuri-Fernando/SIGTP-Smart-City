import pytest
from sigtp.geo import haversine_m,centroid_coverage,scenario_add_stop

def test_distance_identity():assert haversine_m(-23.5,-46.6,-23.5,-46.6)==0

def test_known_distance_latitude():assert 110_000<haversine_m(0,0,1,0)<112_000

def test_weighted_coverage():
    z=[{'population':90,'representative_lat':0,'representative_lon':0},{'population':10,'representative_lat':1,'representative_lon':1}]
    result=centroid_coverage(z,[{'lat':0,'lon':0}],300)
    assert result['percentage']==90 and result['population_covered_demo']==90

def test_no_population_means_unknown_not_zero():
    assert centroid_coverage([],[],500)['percentage'] is None

def test_extra_stop_monotonic():
    z=[{'population':100,'representative_lat':0,'representative_lon':0.01}]
    r=scenario_add_stop(z,[],0,0.01,500)
    assert r['before']==0 and r['after']==100 and r['delta_percentage_points']==100

@pytest.mark.parametrize('radius',[-5,0,10001])
def test_radius_outside_bounds(radius):
    with pytest.raises(ValueError):centroid_coverage([],[],radius)


def test_scenario_without_population_has_no_delta():
    assert scenario_add_stop([], [], 0, 0, 500)["delta_percentage_points"] is None
