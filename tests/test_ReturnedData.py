import json
import os

import netCDF4
import numpy
import pandas
import pytest
import xarray

from viresclient._data_handling import FileReader, ReturnedData, ReturnedDataFile

SUPPORTED_FILETYPES = ("csv", "cdf", "nc")

TEST_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

# # Test data generated from:
# request = SwarmRequest(...)
# request.set_collection("SW_OPER_MAGA_LR_1B")
# request.set_products(measurements=["F","B_NEC"],
#                      sampling_step="PT10S")
# request.set_range_filter(parameter="Latitude",
#                          minimum=0,
#                          maximum=90)
# data = request.get_between(start_time=dt.datetime(2016,1,1),
#                            end_time=dt.datetime(2016,1,1,1), filetype="cdf")
TEST_FILES = {
    "cdf": os.path.join(TEST_DATA_DIR, "test_data_01.cdf"),
    "csv": os.path.join(TEST_DATA_DIR, "test_data_01.csv"),
    "json_from_cdf": os.path.join(TEST_DATA_DIR, "test_data_01_from_cdf.json"),
}


def test_ReturnedDataFile_setup():
    """Test setup of ReturnedDataFile objects

    Enforcement of filetype as 'csv'/'cdf'/'nc' (lower case)
    """
    # CSV/CDF/NC should be converted to csv/cdf/nc
    for filetype in SUPPORTED_FILETYPES:
        retdata = ReturnedDataFile(filetype=filetype.upper())
        assert retdata.filetype == filetype
        retdata = ReturnedDataFile(filetype=filetype)
        assert retdata.filetype == filetype

    # The following should raise a TypeError:
    #  filetype must be csv/cdf/nc
    with pytest.raises(TypeError):
        retdata = ReturnedDataFile(filetype="xyz")
    with pytest.raises(TypeError):
        retdata = ReturnedDataFile(filetype=1)


def test_ReturnedData_setup():
    """Test setup of ReturnedData objects

    Enforcement of filetype as 'csv'/'cdf'/'nc' (lower case)
    """
    # CSV/CDF/NC should be converted to csv/cdf/nc
    for filetype in SUPPORTED_FILETYPES:
        retdata = ReturnedData(filetype=filetype.upper())
        assert retdata.filetype == filetype
        retdata = ReturnedData(filetype=filetype)
        assert retdata.filetype == filetype

    # The following should raise a TypeError:
    #  filetype must be csv/cdf/nc
    with pytest.raises(TypeError):
        retdata = ReturnedData(filetype="xyz")
    with pytest.raises(TypeError):
        retdata = ReturnedData(filetype=1)


def test_ReturnedDataFile_saving(tmpfile):
    """Test saving of ReturnedDataFile

    Writing files with extension checking
    Dealing correctly with overwrite or not
    """
    for filetype in SUPPORTED_FILETYPES:

        # Check that file name and extension checking is enforced
        retdata = ReturnedDataFile(filetype=filetype)
        retdata._write_new_data(b"testtext")
        with pytest.raises(TypeError):
            retdata.to_file(1)
        with pytest.raises(TypeError):
            retdata.to_file(str(tmpfile("testfile.xyz")))

        # Check that not overwriting and overwriting work right
        testfile = str(tmpfile(f"testfile.{filetype}"))
        retdata.to_file(testfile)
        with pytest.raises(FileExistsError):
            retdata.to_file(testfile, overwrite=False)
        retdata.to_file(testfile, overwrite=True)


def test_ReturnedData_saving(tmpfile):
    """Test saving of ReturnedData (single file case only)

    Writing files with extension checking
    Dealing correctly with overwrite or not
    """
    for filetype in SUPPORTED_FILETYPES:

        # Check that file name and extension checking is enforced
        retdata = ReturnedData(filetype=filetype)
        retdata.contents[0]._write_new_data(b"testtext")
        with pytest.raises(TypeError):
            retdata.to_file(1)
        with pytest.raises(TypeError):
            retdata.to_file(str(tmpfile("testfile.xyz")))
        # Repeat for .to_files()
        with pytest.raises(TypeError):
            retdata.to_files([1])
        with pytest.raises(TypeError):
            retdata.to_files([str(tmpfile("testfile.xyz"))])

        # Check that not overwriting and overwriting work right
        testfile = str(tmpfile(f"testfile.{filetype}"))
        retdata.to_file(testfile)
        with pytest.raises(FileExistsError):
            retdata.to_file(testfile, overwrite=False)
        retdata.to_file(testfile, overwrite=True)
        # repeat for .to_files()
        testfile = str(tmpfile(f"testfile2.{filetype}"))
        retdata.to_files([testfile])
        with pytest.raises(FileExistsError):
            retdata.to_files([testfile], overwrite=False)
        retdata.to_files([testfile], overwrite=True)


def test_ReturnedDataFile_dataframe():
    """Test ReturnedDataFile dataframe generation

    Compare generated dataframe with the example file
    Load dataframes from equivalent cdf and csv files.
    Check that the index and column labels match.
    Check that they also match the expected output (in json file).

    """
    # Initalise objects from the stored test data
    data_cdf = ReturnedDataFile(filetype="cdf")
    data_csv = ReturnedDataFile(filetype="csv")
    with open(TEST_FILES["cdf"], "rb") as f:
        data_cdf._write_new_data(f.read())
    with open(TEST_FILES["csv"], "rb") as f:
        data_csv._write_new_data(f.read())
    df_cdf = data_cdf.as_dataframe()
    df_csv = data_csv.as_dataframe()
    # Check equivalency of dataframes loaded from cdf and csv
    assert df_cdf.index.equals(df_csv.index)
    assert set(df_cdf.keys()) == set(df_csv.keys())
    # assert df_cdf.equals(df_csv)
    # Check equivalency to the pre-made dataframe
    df_json = pandas.read_json(TEST_FILES["json_from_cdf"])
    assert df_cdf.index.equals(df_json.index)
    assert set(df_cdf.keys()) == set(df_json.keys())


def test_ReturnedData_dataframe():
    """Test ReturnedData dataframe generation (single file case only)

    Compare generated dataframe with the example file
    Load dataframes from equivalent cdf and csv files.
    Check that the index and column labels match.
    Check that they also match the expected output (in json file).

    """
    # Initalise objects from the stored test data
    data_cdf = ReturnedData(filetype="cdf")
    data_csv = ReturnedData(filetype="csv")
    with open(TEST_FILES["cdf"], "rb") as f:
        data_cdf.contents[0]._write_new_data(f.read())
    with open(TEST_FILES["csv"], "rb") as f:
        data_csv.contents[0]._write_new_data(f.read())
    df_cdf = data_cdf.as_dataframe()
    df_csv = data_csv.as_dataframe()
    # Check equivalency of dataframes loaded from cdf and csv
    assert df_cdf.index.equals(df_csv.index)
    assert set(df_cdf.keys()) == set(df_csv.keys())
    # assert df_cdf.equals(df_csv)
    # Check equivalency to the pre-made dataframe
    df_json = pandas.read_json(TEST_FILES["json_from_cdf"])
    assert df_cdf.index.equals(df_json.index)
    assert set(df_cdf.keys()) == set(df_json.keys())


def test_ReturnedDataFile_xarray():
    """Test ReturnedDataFile xarray generation

    Check that xarray keys and index match that from the dataframe

    """
    # Initalise objects from the stored test data
    data_cdf = ReturnedDataFile(filetype="cdf")
    with open(TEST_FILES["cdf"], "rb") as f:
        data_cdf._write_new_data(f.read())
    ds = data_cdf.as_xarray()
    # Check equivalency to the pre-made dataframe
    df_json = pandas.read_json(TEST_FILES["json_from_cdf"])
    # NB Since xarray v0.11.0, Dataset keys no longer includes "Timestamp"
    assert set(ds.keys()) == set(df_json.keys())
    assert ds.indexes["Timestamp"].equals(df_json.index)


def test_ReturnedData_xarray():
    """Test ReturnedData xarray generation (single file case only)

    Check that xarray keys and index match that from the dataframe

    """
    # Initalise objects from the stored test data
    data_cdf = ReturnedData(filetype="cdf")
    with open(TEST_FILES["cdf"], "rb") as f:
        data_cdf.contents[0]._write_new_data(f.read())
    ds = data_cdf.as_xarray()
    # Check equivalency to the pre-made dataframe
    df_json = pandas.read_json(TEST_FILES["json_from_cdf"])
    # NB Since xarray v0.11.0, Dataset keys no longer includes "Timestamp"
    assert set(ds.keys()) == set(df_json.keys())
    assert ds.indexes["Timestamp"].equals(df_json.index)


def test_ReturnedDataFile_xarray_spacecraft_to_netcdf(tmp_path):
    """Spacecraft is a plain numpy array, so the dataset can be written to netCDF

    Newer xarray keeps pandas.Categorical as an extension array, which
    Dataset.to_netcdf() cannot encode.
    """
    data_cdf = ReturnedDataFile(filetype="cdf")
    with open(TEST_FILES["cdf"], "rb") as f:
        data_cdf._write_new_data(f.read())
    ds = data_cdf.as_xarray()
    assert isinstance(ds["Spacecraft"].variable.data, numpy.ndarray)
    assert ds["Spacecraft"].dtype == object
    assert set(ds["Spacecraft"].values) == {"A"}
    outfile = tmp_path / "test.nc"
    data_cdf.to_netcdf(str(outfile))
    with xarray.open_dataset(outfile, engine="netcdf4") as ds_nc:
        assert (ds_nc["Spacecraft"].values == ds["Spacecraft"].values).all()
        assert ds_nc.indexes["Timestamp"].equals(ds.indexes["Timestamp"])


def _make_reshape_dataset(codes):
    """Flat GVO/OBS-style dataset: one row per (time, site)

    Site "B" is absent at the second time, to check NaN infilling.
    """
    times = pandas.to_datetime(
        ["2020-01-01", "2020-01-01", "2020-02-01"]
    ).values.astype("datetime64[ns]")
    ds = xarray.Dataset(
        {
            "Latitude": (("Timestamp",), [20.0, 10.0, 20.0]),
            "Longitude": (("Timestamp",), [2.0, 1.0, 2.0]),
            "Radius": (("Timestamp",), [7e6, 7e6, 7e6]),
            "B_OB": (("Timestamp", "NEC"), numpy.arange(9.0).reshape(3, 3)),
        },
        coords={"Timestamp": times, "NEC": ["N", "E", "C"]},
    )
    for name, values in codes.items():
        ds[name] = (("Timestamp",), values)
    return ds


def _reshape(ds):
    # Bypass the CDF-reading constructor; reshaping only needs the time variable
    reader = FileReader.__new__(FileReader)
    reader._time_variable = "Timestamp"
    return reader.reshape_dataset(ds)


def _check_reshaped(ds2, codevar, expected_codes):
    assert dict(ds2.sizes) == {"Timestamp": 2, codevar: 2, "NEC": 3}
    assert "Site" not in ds2.dims
    assert "Site" not in ds2.variables
    # The site code is the index of its own dimension
    assert codevar in ds2.indexes
    assert list(ds2.indexes[codevar]) == expected_codes
    for coord in ("Latitude", "Longitude", "Radius"):
        assert ds2[coord].dims == (codevar,)
        assert coord in ds2.coords
    assert list(ds2["Latitude"].values) == [20.0, 10.0]
    assert ds2["B_OB"].dims == (codevar, "Timestamp", "NEC")
    b_ob = ds2["B_OB"].values
    numpy.testing.assert_array_equal(b_ob[0], [[0.0, 1.0, 2.0], [6.0, 7.0, 8.0]])
    numpy.testing.assert_array_equal(b_ob[1, 0], [3.0, 4.0, 5.0])
    assert numpy.isnan(b_ob[1, 1]).all()
    # Label-based selection uses the site code index
    sel = ds2.sel({codevar: expected_codes[1]})
    numpy.testing.assert_array_equal(sel["B_OB"].values[0], [3.0, 4.0, 5.0])


def test_reshape_dataset_one_code():
    """Reshaping on SiteCode gives a SiteCode-indexed dimension"""
    ds = _make_reshape_dataset({"SiteCode": ["A", "B", "A"]})
    _check_reshaped(_reshape(ds), "SiteCode", ["A", "B"])


def test_reshape_dataset_two_codes():
    """Reshaping on IAGA_code + ObsIndex merges them into a SiteCode index"""
    ds = _make_reshape_dataset(
        {"IAGA_code": ["ABG", "ALE", "ABG"], "ObsIndex": ["0", "1", "0"]}
    )
    ds2 = _reshape(ds)
    _check_reshaped(ds2, "SiteCode", ["ABG0", "ALE1"])
    assert list(ds2["IAGA_code"].values[:, 0]) == ["ABG", "ALE"]


def _write_nc(path, grouped):
    history = {
        "inputFiles": ["file1"],
        "baselines": ["baseline1"],
        "software_vers": ["1.0"],
    }
    with netCDF4.Dataset(path, "w") as nc:
        nc.history = json.dumps(history)
        if grouped:
            grp = nc.createGroup("observation_data")
            grp.createDimension("observation", 4)
            var = grp.createVariable("obs_var", "f8", ("observation",))
            var[:] = numpy.arange(4.0)
            grp = nc.createGroup("measurement_data")
            grp.createDimension("measurement", 6)
            grp.createDimension("array_3", 3)
            var = grp.createVariable("meas_var", "f8", ("measurement", "array_3"))
            var[:] = numpy.ones((6, 3))
        else:
            nc.createDimension("observation", 4)
            var = nc.createVariable("obs_var", "f8", ("observation",))
            var[:] = numpy.arange(4.0)


@pytest.mark.parametrize("grouped", [True, False])
def test_ReturnedDataFile_netcdf(tmp_path, grouped):
    """Grouped and ungrouped netCDF files load into xarray"""
    ncfile = tmp_path / "test.nc"
    _write_nc(ncfile, grouped)
    data = ReturnedDataFile(filetype="nc")
    with open(ncfile, "rb") as f:
        data._write_new_data(f.read())

    assert data.sources == [("file1", "baseline1", "1.0")]

    ds = data.as_xarray()
    numpy.testing.assert_array_equal(ds["obs_var"].values, numpy.arange(4.0))
    ds_dict = data.as_xarray_dict()
    if grouped:
        # Groups are merged into one dataset
        assert set(ds.data_vars) == {"obs_var", "meas_var"}
        assert dict(ds.sizes) == {"observation": 4, "measurement": 6, "array_3": 3}
        assert set(ds_dict) == {"observation_data", "measurement_data"}
        assert set(ds_dict["observation_data"].data_vars) == {"obs_var"}
        assert set(ds_dict["measurement_data"].data_vars) == {"meas_var"}
    else:
        assert set(ds.data_vars) == {"obs_var"}
        assert set(ds_dict) == {"group"}
        assert set(ds_dict["group"].data_vars) == {"obs_var"}
    ds.close()
    for ds_group in ds_dict.values():
        ds_group.close()
    data.close()
